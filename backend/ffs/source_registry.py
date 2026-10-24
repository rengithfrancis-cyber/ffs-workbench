"""Source identity is distinct from publication status and procedure validation."""

GOVERNING_SOURCE = {
    'id': 'api-579-2021-user-copy',
    'filename': 'API 579-ASME-FFS-1_2021.pdf',
    'sha256': '1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66',
    'edition_label': 'December 2021', 'pdf_pages': 1478,
    'publication_status': 'unverified',
    'publication_note': 'Supplied PDF carries FOR ASME COMMITTEE USE ONLY. Owner confirmed publication status is unknown.',
    'errata_status': 'errata_1_2023_applied',
    'errata': 'errata-23-879',
    'procedure_review': 'partial_mapping_only',
}

# 0.99.33 (EDR-H72): the issued corrections to the governing source. Applying them does not verify the base PDF's publication status.
ERRATA_SOURCES = [{
    'id': 'errata-23-879', 'title': 'Errata 1 for API 579-1/ASME FFS-1 2021 Edition', 'author': 'D.A. Osage', 'dated': '2023-07-19',
    'version': 4, 'posted': '2023-07-20', 'record': 'ASME committee record 23-879', 'filename': 'R023879.pdf', 'pdf_pages': 108,
    'sha256': 'c157363b903ac77e78ae6e276aa2ec5fa54c96dac0c038d265eaa425964ee873',
    'dispositions': {
        '7': 'applied: Eq. 9B.56 B2 cubic coefficient 5.3462 (weight_function.plate_closed_form_coefficients)',
        '8': 'applied: Eq. 9B.69 gamma quadratic term +0.484875 (same function)',
        '9': 'bibliography only: Annex 9B reference [6]; no calculation uses it',
        '10': 'label only: Table 9B column t/Ri on printed 9B-126; dataset axes unchanged',
        '11': 'label only: Table 9B column a/c on printed 9B-150; dataset axes unchanged',
        '12': 'figure only: dimension a on printed 9B-237; workbench drawings label a from the entered depth',
        '13': 'figure only: dimension a on printed 9B-242; as item 12',
        '14': 'already satisfied: Table 9C.1 column read as a/t (EDR-A04)',
        '15': 'already satisfied: Table 9C.3 column read as a/t',
        '16': 'applied: Eqs. 9F.3/9F.4 leading minus sign (toughness_9f.subsize_charpy)',
        '17': 'applied: 9F.4.2.1(e) truncation refers to 9F.4.4.2(b), X̄ ≤ 15 / J ≤ 150 (toughness_9f4 text)',
        '18': 'already satisfied: 9F.70/9F.71 beta compares C_V with 28 J / 20 ft-lb (master_curve.charpy_t28, EDR-A06)',
        '19': 'applied: post-1990 J = 100 (t0_shifts.J_VINTAGE)',
        '20': 'cross-reference only: 9F.5.3.6 refers to 9F.5.2.3',
        '21': 'out of scope: Annex 9J (Level 2 MAT not implemented); keep with a future 9J increment',
        '22': 'out of scope: Annex 9J temperatures 120 °C / 248 °F; keep with a future 9J increment',
        '1-6, 23-29': 'out of scope: Annexes 2D/2E labels, Parts 7, 10, 10B, 14, 14B are not implemented by this application',
    },
}]
