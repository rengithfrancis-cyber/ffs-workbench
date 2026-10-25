"""0.99.45 (Codex R-67/R-68, EDR-H86): the structure of a calculation as entered — a dict that may lack numbers, as a template keeps only
some inputs. `structure_error` checks it against CalculationRequest without asking for completeness: every block the model has must be a set
of options (a dict), every list a list, every choice one of its options and every text a text; any number may be blank. `with_defaults`
fills the non-numeric defaults (choices, texts, switches) of the route blocks that are present, as the model would, and never a number. The
route match, the template saved and the template applied in the editor all read the calculation through these two, so they see the same
route. Other blocks are kept exactly as entered (a kept step round-trips unchanged).

0.99.46 (Codex R-70, EDR-H87): blank is a number's state, not every field's. Null is accepted only where the model allows null (an optional
block or value) or for a number; a null list, block, text, switch or choice — including a null member of a list of blocks — is malformed.
A member missing from a present block is: blank for a number; an empty text for a required text (visibly incomplete, editable); its model
default for a collection or block with one (an empty review set, the 'unknown' declarations, the uniform residual), filled by
`with_defaults` everywhere the calculation is read; and otherwise malformed (a required list, block or choice has no stated value and no
default, so nothing is invented for it).

0.99.47 (Codex R-71, EDR-H88): a list's length is its structure, not its completeness. A list with fewer or more members than the model
allows (a five-coefficient row with four or six, an [x, σ] point with three, an empty load-case set) is malformed: the editor renders the
members it is given, so a missing position has no field, and the model refuses an extra one, which is not discarded. A blank member (null)
keeps its position and is an incomplete number."""
import copy
import types
import typing

from pydantic import BaseModel
from pydantic.fields import FieldInfo

NUMBER = (int, float)


def _parts(a):
    """(kind, args, optional) of an annotation, with Annotated metadata removed."""
    while typing.get_origin(a) is typing.Annotated:
        a = typing.get_args(a)[0]
    o = typing.get_origin(a)
    if o in (typing.Union, types.UnionType):
        args = [x for x in typing.get_args(a) if x is not type(None)]
        optional = len(args) < len(typing.get_args(a))
        if len(args) == 1:
            kind, inner, _ = _parts(args[0])
            return kind, inner, optional
        return 'union', args, optional
    if isinstance(a, type) and issubclass(a, BaseModel):
        return 'model', a, False
    if o is typing.Literal:
        return 'choice', typing.get_args(a), False
    if o in (list, tuple):
        return 'list', typing.get_args(a), False
    if o is dict:
        return 'dict', typing.get_args(a), False
    if a is bool:
        return 'switch', None, False
    if a in (int, float):
        return 'number', None, False
    if a is str:
        return 'text', None, False
    return 'any', None, False


def _bounds(a, meta=()):
    """(least, most) members a list annotation allows, from its Field metadata (`meta`, a model field's) and any Annotated layers."""
    items = list(meta)
    while True:
        if typing.get_origin(a) is typing.Annotated:
            items += typing.get_args(a)[1:]
            a = typing.get_args(a)[0]
        elif typing.get_origin(a) in (typing.Union, types.UnionType) and len([x for x in typing.get_args(a) if x is not type(None)]) == 1:
            a = next(x for x in typing.get_args(a) if x is not type(None))
        else:
            break
    if typing.get_origin(a) is tuple and typing.get_args(a) and typing.get_args(a)[-1] is not Ellipsis:
        return len(typing.get_args(a)), len(typing.get_args(a))         # a fixed tuple: one member per position
    least, most = 0, None
    for m in items:
        for x in (m.metadata if isinstance(m, FieldInfo) else [m]):
            least = max(least, getattr(x, 'min_length', None) or 0)
            most = getattr(x, 'max_length', None) if getattr(x, 'max_length', None) is not None else most
    return least, most


def _count(least, most):
    return f'exactly {least}' if least == most else f'{least} to {most}' if most is not None else f'at least {least}'


def _error(value, a, path, meta=()):
    """The first structural defect of `value` against annotation `a` ('' when none); `meta` is the model field's metadata."""
    kind, args, optional = _parts(a)
    where = '.'.join(map(str, path)) or 'calculation'
    if value is None:                                   # blank: a number to be entered, or an optional block or value not used
        return '' if optional or kind in ('number', 'any') else f'{where} is empty (null) but must be {_NOUN.get(kind, "given")}'
    if kind == 'model':
        if not isinstance(value, dict):
            return f'{where} is not a set of options'
        for k, info in args.model_fields.items():
            if k in value:
                e = _error(value[k], info.annotation, path + [k], info.metadata)
                if e:
                    return e
            elif info.is_required():
                kk = _parts(info.annotation)
                if not kk[2] and kk[0] not in ('number', 'text', 'any'):
                    return f'{where}.{k} is missing'
        return ''
    if kind == 'union':
        tag, branches = _tagged(args)
        if tag and isinstance(value, dict):
            # 0.99.46 (R-70): a block that is one of several methods names its method (mode); every branch defaults its own, so a
            # missing tag would otherwise pass as any of them
            if value.get(tag) in (None, ''):
                return f'{where}.{tag} is missing'
            if not isinstance(value[tag], (str, int, float, bool)) or value[tag] not in branches:
                return f'{where}.{tag} is not one of its options ({", ".join(map(str, branches))})'
            return _error(value, branches[value[tag]], path)
        errors = [_error(value, x, path) for x in args]
        return '' if '' in errors else errors[0]
    if kind == 'list':
        if not isinstance(value, (list, tuple)):
            return f'{where} is not a list'
        least, most = _bounds(a, meta)
        if len(value) < least or (most is not None and len(value) > most):
            # 0.99.47 (R-71): the editor renders the members given, so a missing position has no field; an extra one is not dropped
            return f'{where} has {len(value)} members but must have {_count(least, most)}'
        inner = args[0] if args and (len(args) == 1 or args[-1] is Ellipsis) else None
        for i, v in enumerate(value):
            e = _error(v, inner if inner is not None else (args[i] if i < len(args) else typing.Any), path + [i])
            if e:
                return e
        return ''
    if kind == 'dict':
        if not isinstance(value, dict):
            return f'{where} is not a set of options'
        for k, v in value.items():
            e = _error(v, args[1] if args else typing.Any, path + [k])
            if e:
                return e
        return ''
    if kind == 'choice':
        if isinstance(value, (dict, list)) or (value not in args and value != ''):
            return f'{where} is not one of its options ({", ".join(map(str, args))})'
        return ''
    if kind == 'number':
        ok = (isinstance(value, NUMBER) and not isinstance(value, bool)) or value == ''
        return '' if ok else f'{where} is not a number'
    if kind == 'switch':
        return '' if isinstance(value, bool) else f'{where} is not yes or no'
    if kind == 'text':
        return '' if isinstance(value, str) else f'{where} is not a text'
    return ''


def _tagged(args):
    """(tag, {tag value: branch model}) for a union of blocks told apart by one choice field, else (None, {})."""
    models = [_parts(x)[1] for x in args if _parts(x)[0] == 'model']
    if len(models) < 2 or len(models) != len(args):
        return None, {}
    for tag in models[0].model_fields:
        kinds = [_parts(m.model_fields[tag].annotation) if tag in m.model_fields else None for m in models]
        if all(k and k[0] == 'choice' for k in kinds):
            branches = {v: m for m, k in zip(models, kinds) for v in k[1]}
            if len(branches) == sum(len(k[1]) for k in kinds):
                return tag, branches
    return None, {}


_NOUN = {'model': 'a set of options', 'union': 'a set of options', 'list': 'a list', 'dict': 'a set of options', 'choice': 'one of its options',
         'text': 'a text', 'switch': 'yes or no'}


def _has_number(node):
    if isinstance(node, dict):
        return any(_has_number(v) for v in node.values())
    if isinstance(node, (list, tuple)):
        return any(_has_number(v) for v in node)
    return isinstance(node, NUMBER) and not isinstance(node, bool)


def structure_error(calc):
    """The first structural defect of a partial calculation, as a sentence ('' when it is well formed)."""
    from .models import CalculationRequest
    if not isinstance(calc, dict):
        return 'The calculation is not a set of options.'
    if not isinstance(calc.get('example_id'), str):
        return 'The calculation names no method family or template.'
    if calc.get('inputs') is None:
        return 'The calculation has no inputs block.'
    e = _error(calc, CalculationRequest, [])
    return f'The calculation is not well formed: {e}.' if e else ''


def _fill(value, a, route):
    """Missing members of the present blocks: required texts as empty texts and collections or blocks with a model default as that default
    (when it carries no number), everywhere; in a route block (`route`) also the choice, text and switch defaults. Never a number."""
    kind, args, _ = _parts(a)
    if kind == 'union' and isinstance(value, dict):
        tag, branches = _tagged(args)
        fits = [branches[value[tag]]] if tag and isinstance(value.get(tag), str) and value[tag] in branches else \
            [_parts(x)[1] for x in args if _parts(x)[0] == 'model' and not _error(value, x, [])]
        kind, args = ('model', fits[0]) if len(fits) == 1 else ('any', None)
    if kind == 'model' and isinstance(value, dict):
        for k, info in args.model_fields.items():
            if k in value:
                value[k] = _fill(value[k], info.annotation, route)
            elif info.is_required():
                if _parts(info.annotation)[0] == 'text' and not _parts(info.annotation)[2]:
                    value[k] = ''
            else:
                default = info.get_default(call_default_factory=True)
                if isinstance(default, BaseModel):
                    default = default.model_dump(mode='json')
                if isinstance(default, (dict, list, tuple)) and not _has_number(default):
                    value[k] = copy.deepcopy(list(default) if isinstance(default, tuple) else default)
                elif route and isinstance(default, (str, bool)):     # choices, texts and switches; never a number
                    value[k] = default
    elif kind == 'list' and isinstance(value, list) and args and (len(args) == 1 or args[-1] is Ellipsis):
        value = [_fill(v, args[0], route) for v in value]
    elif kind == 'dict' and isinstance(value, dict) and args:
        value = {k: _fill(v, args[1], route) for k, v in value.items()}
    return value


def with_defaults(calc):
    """A copy of a well-formed partial calculation with the missing members of its present blocks filled (see _fill): the non-numeric
    defaults of the route block and tee junction, and in every block the required texts and defaulted collections. No top-level block is
    added and no number is supplied."""
    from .models import CalculationRequest
    from .solution_guide import ROUTE_BLOCKS
    calc = copy.deepcopy(calc)
    for g, v in calc.items():
        if g in CalculationRequest.model_fields and isinstance(v, (dict, list)):
            calc[g] = _fill(v, CalculationRequest.model_fields[g].annotation, g in ROUTE_BLOCKS + ('tee_junction',))
    return calc
