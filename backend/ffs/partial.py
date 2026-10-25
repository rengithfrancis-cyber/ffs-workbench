"""0.99.45 (Codex R-67/R-68, EDR-H86): the structure of a calculation as entered — a dict that may lack numbers, as a template keeps only
some inputs. `structure_error` checks it against CalculationRequest without asking for completeness: every block the model has must be a set
of options (a dict), every list a list, every choice one of its options and every text a text; any number may be blank. `with_defaults`
fills the non-numeric defaults (choices, texts, switches) of the route blocks that are present, as the model would, and never a number. The
route match, the template saved and the template applied in the editor all read the calculation through these two, so they see the same
route. Other blocks are kept exactly as entered (a kept step round-trips unchanged)."""
import copy
import types
import typing

from pydantic import BaseModel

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


def _error(value, a, path):
    """The first structural defect of `value` against annotation `a` ('' when none)."""
    if value is None:
        return ''                                       # blank: a number to be entered, or a block not used
    kind, args, _ = _parts(a)
    where = '.'.join(map(str, path)) or 'calculation'
    if kind == 'model':
        if not isinstance(value, dict):
            return f'{where} is not a set of options'
        for k, v in value.items():
            if k in args.model_fields:
                e = _error(v, args.model_fields[k].annotation, path + [k])
                if e:
                    return e
        return ''
    if kind == 'union':
        errors = [_error(value, x, path) for x in args]
        return '' if '' in errors else errors[0]
    if kind == 'list':
        if not isinstance(value, (list, tuple)):
            return f'{where} is not a list'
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


def _fill(value, a):
    kind, args, _ = _parts(a)
    if kind == 'union' and isinstance(value, dict):
        fits = [x for x in args if _parts(x)[0] == 'model' and not _error(value, x, [])]
        kind, args = ('model', _parts(fits[0])[1]) if len(fits) == 1 else ('any', None)
    if kind == 'model' and isinstance(value, dict):
        for k, info in args.model_fields.items():
            if k in value:
                value[k] = _fill(value[k], info.annotation)
            elif not info.is_required():
                default = info.get_default(call_default_factory=True)
                if isinstance(default, (str, bool)):    # choices, texts and switches; never a number, list or block
                    value[k] = default
    elif kind == 'list' and isinstance(value, list) and args and (len(args) == 1 or args[-1] is Ellipsis):
        value = [_fill(v, args[0]) for v in value]
    elif kind == 'dict' and isinstance(value, dict) and args:
        value = {k: _fill(v, args[1]) for k, v in value.items()}
    return value


def with_defaults(calc):
    """A copy of a well-formed partial calculation with the non-numeric defaults of its present route blocks (and tee junction) filled; no
    block is added, no number is supplied and no other block is changed."""
    from .models import CalculationRequest
    from .solution_guide import ROUTE_BLOCKS
    calc = copy.deepcopy(calc)
    for g in ROUTE_BLOCKS + ('tee_junction',):
        if isinstance(calc.get(g), dict):
            calc[g] = _fill(calc[g], CalculationRequest.model_fields[g].annotation)
    return calc
