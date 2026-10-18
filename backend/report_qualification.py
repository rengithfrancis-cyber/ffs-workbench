"""Source and method qualification printed in every standalone report (0.96.1, enterprise review finding E-03, EDR-H34).

A report leaves the application: whoever receives it must see the status of the source and of the methods behind it. The block is
application-owned text built from the source registry and the coverage inventory. Recorded text (notes, evidence, review comments,
source names, engine notes) is printed verbatim elsewhere in the report; nothing is rewritten.
"""
from datetime import datetime, timezone
from html import escape

from .ffs.coverage import coverage_summary
from .ffs.source_registry import GOVERNING_SOURCE

QUALIFICATION_VERSION = '1.0.0'


def _words(value):
    return str(value).replace('_', ' ')


def qualification_rows(kind, template_version, *, generated=None):
    """(label, plain text) rows; the caller escapes them for its layout."""
    from .app import APP_VERSION  # imported at call time: app imports the report modules
    source, inventory = GOVERNING_SOURCE, coverage_summary()
    generated = generated or datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    return [
        ('Governing source', f"API 579-1/ASME FFS-1:2021 ({source['edition_label']}); registered copy {source['filename']}, "
                             f"SHA-256 {source['sha256']}."),
        ('Source status', f"Publication status {_words(source['publication_status'])}; errata {_words(source['errata_status'])}; "
                          f"procedure review {_words(source['procedure_review'])}. {source['publication_note']}"),
        ('Method qualification', f"{_words(inventory['qualification_status']).capitalize()} (coverage inventory {inventory['version']}). "
                                 'The implemented calculations are checked by automated tests, including published worked examples where '
                                 'they exist; that is implementation verification, not independent engineering qualification.'),
        ('Engineering basis', 'Interpretations and implementation choices are recorded in the engineering decisions register (EDR); '
                              'references such as EDR-C40 point to its entries, which await independent engineering verification.'),
        ('Disposition', 'Fitness-for-service disposition not evaluated. Code applicability, the inspection basis and equipment '
                        'acceptance remain the responsibility of the assessing engineer.'),
        ('This rendition', f"Generated {generated} on request from the stored record by the {kind} template {template_version} "
                           f"(FFS Workbench {APP_VERSION}; qualification block {QUALIFICATION_VERSION}). Recorded notes, evidence and "
                           'source text print verbatim. This is a rendition of the stored record, not an issued deliverable.'),
    ]


def qualification_table(kind, template_version, *, generated=None):
    """A titled two-column table for the single-page reports (saved run, study, tool run, re-run)."""
    rows = ''.join(f'<tr><th>{escape(label)}</th><td>{escape(value)}</td></tr>'
                   for label, value in qualification_rows(kind, template_version, generated=generated))
    return (f'<section class="report-qualification" id="report-qualification"><h2>Source and method qualification</h2>'
            f'<table class="qualification"><tbody>{rows}</tbody></table></section>')
