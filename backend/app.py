import hashlib
from uuid import uuid4
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .ffs import ENGINE_VERSION
from .ffs.engine import calculate, fad_ordinate
from .ffs.examples import ANNEXES, demethanizer_inventory, list_examples, list_families
from .ffs.characterization import characterize
from .ffs.coa import crack_opening_area
from .ffs.infinite_crack import infinite_crack
from .ffs.crack_growth import PRESETS as GROWTH_PRESETS, crack_growth
from .ffs.rainflow import rainflow
from .ffs.through_wall import through_wall
from .ffs.lbb import lbb
from .ffs.multiple_flaws import evaluate_flaw_group
from .review_flags import review_flags
from .reviews import DISPOSITIONS, INDEPENDENCE, INDEPENDENCE_TITLES, RECORD_TYPES, REVIEW_VERSION, ROLES, STATES, check_independence, unreviewed, validate_review
from .comments import summary as comment_summary, threads as comment_threads
from .materials import LIBRARY_VERSION, TABLE_2E7, groups as material_groups, provenance_text, strength_2e7
from .pdf import PDF_VERSION, PdfUnavailable, find_browser, html_to_pdf
from .rerun import RERUN_VERSION, compare as rerun_compare, rerun_html, summary_rows as rerun_summary
from .policy import acceptance_refusal, BASIS_FIELDS, DEFAULT_POLICY, OPTIONS as POLICY_OPTIONS, POLICY_VERSION, blocking as policy_blocking, default_record as default_policy_record, evaluate as evaluate_policy, independence_rule, refusal as policy_refusal
from .identity import IDENTITY_VERSION, ROLES as ACCOUNT_ROLES, ROLE_SETS as ACCOUNT_ROLE_SETS, engineering_role, roles_of, SESSION_COOKIE, SESSION_HOURS, SignInLimiter, hash_password, sign_in_client, sign_in_key, sign_in_window_start, is_mutation, may_manage_accounts, may_review, new_token, public, session_expiry, token_hash, verify_password
from .ffs.models import SolutionDeclaration, CircumferentialRequest, LongitudinalRequest, CharpyToughnessRequest, ToughnessEstimationRequest, GrowthLawsRequest, SphereRequest, PlateRequest, EmbeddedRequest, NozzleRequest, BarRequest, RingRequest, FilletRequest, WeightFunctionRequest, HoleRequest, Level1Request, PrimaryProfileRequest, CalculationRequest, CharacterizationPreview, CrackGrowthRequest, CrackOpeningAreaRequest, StressAnalysisRequest, InfiniteCrackRequest, MultipleFlawPreview, RainflowRequest, SaveRequest, ThroughWallRequest, LbbRequest
from .ffs.source_registry import GOVERNING_SOURCE
from .ffs.coverage import coverage_summary, coverage_page, coverage_export
from .ffs.applicability import DECLARATION_FIELDS, NUMERIC_DECLARATIONS, REGISTER_VERSION, REVIEW_RULES, evaluate_applicability
from .comparison import compare_runs
from .development import development_summary
from .engineering_report import ENGINEERING_REPORT_VERSION, render_engineering_report, render_project_report
from .figures import BASE_COLOR, FIGURE_VERSION, fad_chart, figure_payload, selection as figure_selection
from .reports import RUN_REPORT_VERSION, render_report
from .report_qualification import QUALIFICATION_VERSION
from .study_reports import render_study_report, STUDY_REPORT_VERSION
from .saved_studies import ARCHIVE_VERSION, SaveStudyRequest, save_study
from .tool_runs import SaveToolRunRequest, TOOL_RUN_VERSION, save_tool_run, with_fingerprint
from .tool_report import TOOL_REPORT_VERSION, tool_run_report
from .access import ACCESS_VERSION, LOCAL_ONLY, LOOPBACK_HOSTS, MODES as ACCESS_MODES, SIGN_IN_REQUIRED, access_mode, is_local_request, is_public
from .db import is_postgres_url, with_password
from .templates import KIND as TEMPLATE_KIND, build as build_template
from .storage import SCHEMA_VERSION, IssuanceConflict, RecordNotFound, RevisionConflict, Store
from .issuance import ISSUANCE_VERSION, MAX_PACKAGE_BYTES, CONCLUSIONS as ISSUANCE_CONCLUSIONS, CONCLUSION_TITLES, archived_provenance, check_issuable as issuance_check, independence_statement as issuance_independence, payload as issuance_payload, with_supersession, now as now_iso
from .studies import MAX_CASES, MIN_CASES, STUDY_VERSION, StudyRequest, preview_study
from .membership import MEMBERSHIP_VERSION, NEED_TITLES, ROLE_TITLES as PROJECT_ROLE_TITLES, VISIBILITIES, can_see, needs_of, review_need
from .workspace_models import ProjectMemberSet, ProjectVisibilitySet, TemplateCreate, CommentCreate, CompareRequest, LoginRequest, MaterialCreate, PasswordChange, PolicyDocument, StrengthQuery, UserCreate, WeldProcedureCreate, DraftCreate, DraftUpdate, FlawFigureRequest, ProjectCreate, ProjectUpdate, RunDraft, ReviewFlagsRequest, ReviewCreate, IssuanceCreate, FinderSearch, FinderInterpret

ROOT = Path(__file__).resolve().parents[1]
APP_VERSION = '0.99.76'
UNKNOWN_USER_HASH = hash_password('not-an-account')


def development_versions():
    from .ffs import charpy_9f as charpy_module, toughness_9f4 as estimation_module, growth_laws_9f5 as laws_module, coa, crack_growth as growth, infinite_crack as infinite, lbb as lbb_module, longitudinal as longitudinal_module, rainflow as rainflow_module, stress_analysis as stress_analysis_module, through_wall as tw
    from .storage import SCHEMA_VERSION
    from .study_reports import STUDY_REPORT_VERSION
    return {'application': APP_VERSION, 'engine': ENGINE_VERSION, 'applicability_register': REGISTER_VERSION,
            'study_report_template': STUDY_REPORT_VERSION, 'engineering_report_template': ENGINEERING_REPORT_VERSION, 'flaw_figures': FIGURE_VERSION, 'primary_profile_builder': '1.0.0', 'level1_screening': '1.0.0', 'circumferential_crack_calculator': '1.1.0', 'sphere_crack_calculator': '1.1.0', 'plate_crack_calculator': '1.1.0', 'embedded_crack_calculator': '1.1.0', 'nozzle_crack_calculator': '1.1.0', 'bar_crack_calculator': '1.1.0', 'ring_crack_calculator': '1.4.0', 'fillet_crack_calculator': '1.2.0', 'weight_function_calculator': '1.5.0', 'hole_crack_calculator': '1.2.0', 'remaining_life_workflow': '1.0.0', 'study': STUDY_VERSION, 'archive': ARCHIVE_VERSION, 'sqlite_schema': SCHEMA_VERSION, 'tool_run_record': TOOL_RUN_VERSION, 'tool_report_template': TOOL_REPORT_VERSION, 'material_fad_provider': '1.0.0',
            'coa_calculator': coa.COA_VERSION, 'stress_analysis_calculator': stress_analysis_module.STRESS_ANALYSIS_VERSION, 'crack_growth_calculator': growth.GROWTH_VERSION, 'rainflow_counter': rainflow_module.RAINFLOW_VERSION,
            'infinite_crack_calculator': infinite.CALCULATOR_VERSION, 'through_wall_calculator': tw.CALCULATOR_VERSION, 'longitudinal_crack_calculator': longitudinal_module.CALCULATOR_VERSION, 'charpy_toughness_calculator': charpy_module.CHARPY_VERSION, 'toughness_estimation_calculator': estimation_module.ESTIMATION_VERSION, 'growth_laws_calculator': laws_module.LAWS_VERSION, 'lbb_calculator': lbb_module.LBB_VERSION,
            'access_control': ACCESS_VERSION, 'run_report_template': RUN_REPORT_VERSION, 'report_qualification': QUALIFICATION_VERSION, 'rerun_comparison': RERUN_VERSION,
            'review_record': REVIEW_VERSION, 'workspace_policy': POLICY_VERSION, 'issuance_record': ISSUANCE_VERSION, 'project_membership': MEMBERSHIP_VERSION,
            'governing_source': dict(GOVERNING_SOURCE)}


REPORT_HEADERS = {
    'Content-Security-Policy': "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'",
    'X-Content-Type-Options': 'nosniff',
}


LOCAL_HOSTS = list(LOOPBACK_HOSTS)   # one list with access.py, whose local-mode argument relies on it (0.97.2)


def deployment_settings():
    """0.93.0 (EDR-H28): deployment configuration from the environment. Unset, the app is the local single-user workbench."""
    hosts = [h.strip() for h in os.environ.get('FFS_ALLOWED_HOSTS', '').split(',') if h.strip()]
    url = os.environ.get('FFS_DATABASE_URL')
    if url and not is_postgres_url(url):
        # Never fall back to a SQLite file named after a mistyped URL.
        raise RuntimeError('FFS_DATABASE_URL must be a postgres:// or postgresql:// URL; unset it to use the SQLite file in FFS_DB_PATH.')
    password = os.environ.get('FFS_DATABASE_PASSWORD')
    if url and password:
        url = with_password(url, password)   # 0.93.1: the password arrives separately (AWS Secrets Manager)
    # '*' leaves host checking to the load balancer in front (AWS: the listener forwards only the configured domain).
    allowed = ['*'] if '*' in hosts else LOCAL_HOSTS + hosts
    return {'database': url or os.environ.get('FFS_DB_PATH', ROOT / 'data' / 'workbench.sqlite'),
            'schema': os.environ.get('FFS_DATABASE_SCHEMA') or None, 'allowed_hosts': allowed,
            'secure_cookies': os.environ.get('FFS_COOKIE_SECURE') == '1', 'mode': os.environ.get('FFS_MODE', 'local-development')}


def datasheet_fields():
    from .datasheet import FIELDS
    return [{'key': k, 'label': l, 'clause': c, 'level': lv, 'choices': [list(x) for x in ch] if ch else None} for k, l, c, lv, ch in FIELDS] + \
        [{'key': 'growth_model', 'label': 'Crack growth model and constants, accounting for the environment (when remaining life is evaluated)', 'clause': '9.3.5.3', 'level': 3, 'choices': None}]


def create_app(db_path=None, access=None):
    settings = deployment_settings()
    # 0.97.0 (E-01, EDR-H35): a deployment always requires accounts; access_mode() refuses an open deployment at startup.
    access = access or access_mode()
    if access not in ACCESS_MODES:
        raise RuntimeError(f'Unknown access mode "{access}".')
    settings['access'] = access
    closed = {'docs_url': None, 'redoc_url': None, 'openapi_url': None} if access == 'accounts' else {}
    app = FastAPI(title="FFS Workbench", version=APP_VERSION, **closed)
    store = Store(db_path or settings['database'], schema=None if db_path else settings['schema'])
    sign_in_limiter = app.state.sign_in_limiter = SignInLimiter()
    from .finder_model import Interpreter
    app.state.finder_interpreter = Interpreter(store)   # 0.99.29: the finder's model reader (off without FFS_FINDER_MODEL)

    @app.middleware('http')
    async def identity(http: Request, call_next):
        # 0.84.0: resolve the signed-in user from the session cookie; once the workspace has accounts, changes need a user.
        if settings['access'] == 'local' and not is_local_request(http.client.host if http.client else None, http.headers):
            # 0.97.2 (R-01): the open local mode answers this computer only; a networked request gets nothing, static files included.
            return JSONResponse(status_code=403, content={'detail': LOCAL_ONLY}, headers={'Cache-Control': 'no-store'})
        token = http.cookies.get(SESSION_COOKIE)
        http.state.actor = store.session_user(token_hash(token)) if token else None
        if settings['access'] == 'accounts':
            # Every API route except the public allowlist needs a signed-in, enabled account: reads, reports, PDFs, exports,
            # comparisons, re-runs, calculations and account administration alike. The reply carries no workspace content.
            if http.state.actor is None and not is_public(http.method, http.url.path):
                return JSONResponse(status_code=401, content={'detail': SIGN_IN_REQUIRED}, headers={'Cache-Control': 'no-store'})
            return await call_next(http)
        if http.state.actor is None and is_mutation(http.method, http.url.path):
            if store.has_users():
                return JSONResponse(status_code=401, content={'detail': 'Sign in to change the workspace.'}, headers={'Cache-Control': 'no-store'})
            if current_policy()['policy'].get('require_sign_in') and not (http.method == 'POST' and http.url.path == '/api/users'):
                return JSONResponse(status_code=401, content={'detail': 'The workspace policy requires sign-in; create the first account (an approver) to continue.'},
                                    headers={'Cache-Control': 'no-store'})
        return await call_next(http)

    # Starlette runs the last-registered middleware first: trusted host (400), then security headers on every reply including the
    # identity middleware's 401/403, then identity (0.97.2, review of R-01).
    @app.middleware('http')
    async def security_headers(http: Request, call_next):
        response = await call_next(http)
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('Referrer-Policy', 'same-origin')
        # 0.99.59 (EDR-H96): every reply names the running application, so a page loaded before a deployment can tell it is stale;
        # the page and its scripts are revalidated on every load (ETag, 304 when unchanged), so a plain reload is enough to update.
        response.headers.setdefault('X-FFS-Version', APP_VERSION)
        if not http.url.path.startswith('/api/'):
            response.headers.setdefault('Cache-Control', 'no-cache')
        if settings['secure_cookies']:
            response.headers.setdefault('Strict-Transport-Security', 'max-age=31536000')
        return response

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings['allowed_hosts'])

    def validated_calculation(calculation):
        # An incomplete form (0.94.0) is a 422 with the reasons, never a server error.
        from pydantic import ValidationError
        try:
            return CalculationRequest.model_validate(calculation)
        except ValidationError as exc:
            raise HTTPException(422, '; '.join(str(e['msg']).removeprefix('Value error, ') for e in exc.errors())) from exc

    def actor_of(http):
        return getattr(http.state, 'actor', None)

    # ---- project membership (0.99.32, firm-access design §3, EDR-H71): every route that names a project, draft or record checks it
    MISSING = {'assessment': 'Assessment not found.', 'tool_run': 'Saved tool run not found.', 'study': 'Saved study not found.',
               'draft': 'Assessment draft or revision not found.', 'project': 'Project not found.'}

    def is_administrator(actor):
        return bool(actor and may_manage_accounts(actor['role']))

    def project_guard(http, project_id, need, missing='Project not found.', alternative=None):
        """404 when the project does not exist for this account (restricted and not a member), 403 when its role lacks `need` (or
        `alternative`). A standalone record (project_id None) and an unknown project pass; the route's own lookup answers the latter."""
        if project_id is None:
            return
        actor = actor_of(http)
        access, admin = store.project_access(project_id), is_administrator(actor)
        if not can_see(actor, access, admin):
            raise HTTPException(404, missing)
        held = needs_of(actor, access, admin)
        if need not in held and (alternative is None or alternative not in held):
            raise HTTPException(403, f'Your role in this project does not allow you to {NEED_TITLES[need]} it; a project lead can change the membership.')

    def record_guard(http, record_type, record_id, need, missing=None):
        """The project check of a saved record or draft: the record's project decides; an unknown record passes to the route's lookup."""
        exists, project_id = store.record_project(record_type, record_id)
        if exists:
            project_guard(http, project_id, need, missing or MISSING[record_type])

    def hidden_for(http):
        """The restricted projects this account does not see: their records are left out of every list."""
        actor = actor_of(http)
        return store.hidden_project_ids(actor['id'] if actor else None)

    def project_view(http, project):
        """A project row with its visibility and what the signed-in account may do in it (for the interface; the routes re-check)."""
        actor = actor_of(http)
        access, admin = store.project_access(project['id']), is_administrator(actor)
        role = access['members'].get(actor['id']) if actor else None
        return {**project, 'visibility': access['visibility'], 'project_role': role, 'may': sorted(needs_of(actor, access, admin)),
                'member_count': len(access['members'])}

    def current_policy():
        return store.policy() or default_policy_record()

    def policy_checks(request_dict, basis):
        rec = current_policy()
        checks = evaluate_policy(rec['policy'], request_dict, basis)
        return {'policy_name': rec['policy']['name'], 'sequence': rec['sequence'], 'checks': checks, 'blocking': [c['id'] for c in policy_blocking(checks)]}

    def check_level3_study(request_dict, http=None):
        # 9.4.4.2 (0.90.0): a Level 3 record that names a saved study must name one in this workspace (0.99.32: one the account may read).
        study_id = ((request_dict or {}).get('level3') or {}).get('study_id')
        if study_id:
            message = f'The Level 3 uncertainty study "{study_id}" is not a saved study in this workspace (9.4.4.2).'
            try:
                store.study(study_id)
                if http is not None:
                    record_guard(http, 'study', study_id, 'read', missing=message)
            except RecordNotFound as exc:
                raise HTTPException(422, message) from exc
            except HTTPException as exc:
                raise HTTPException(422, message) from exc

    def refuse_if_policy_blocks(request_dict, basis, http=None):
        check_level3_study(request_dict, http)
        rec = current_policy()
        message = policy_refusal(rec['policy'], evaluate_policy(rec['policy'], request_dict, basis))
        if message:
            raise HTTPException(422, message)

    def report_policy(record_type, record_id, review):
        """Policy block for a report: refuse printing when the policy blocks unaccepted reports and the record is not accepted."""
        rec = current_policy()
        if rec['policy'].get('print_unaccepted') == 'block' and (review or {}).get('state') != 'accepted':
            raise HTTPException(409, f'Workspace policy "{rec["policy"]["name"]}" does not print a report before the record is accepted; '
                                     f'the {record_type.replace("_", " ")} is {(review or {}).get("state", "unreviewed")}.')
        return rec

    def audit(http, action, record_type=None, record_id=None, **detail):
        return store.audit(actor_of(http), action, record_type, record_id, detail)

    def save_audit(http, action, **detail):
        """0.98.1 (Codex R-06): the `*_saved` entry a store save writes in its own transaction, so no record exists without its author."""
        return {'actor': actor_of(http), 'action': action, 'detail': detail}

    def set_session(response, user):
        token = new_token()
        store.create_session(user['id'], token_hash(token), session_expiry())
        response.set_cookie(SESSION_COOKIE, token, httponly=True, samesite='strict', max_age=SESSION_HOURS*3600, path='/',
                            secure=settings['secure_cookies'])

    @app.exception_handler(RecordNotFound)
    async def missing_record(_request, exc):
        return JSONResponse(status_code=404, content={'detail': str(exc)})

    @app.exception_handler(RevisionConflict)
    async def revision_conflict(_request, exc):
        return JSONResponse(status_code=409, content={'detail': str(exc)})

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request, exc):
        # Do not serialize nonfinite raw input values back into JSON errors.
        return JSONResponse(status_code=422, content={"detail": [
            {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
            for error in exc.errors()
        ]})

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": APP_VERSION, "engine_version": ENGINE_VERSION, "mode": settings['mode'], "database": store.dialect}

    @app.get('/api/ready')
    def ready():
        """Readiness for a load balancer or orchestrator: 200 only when the database answers."""
        try:
            store.ping()
        except Exception:  # noqa: BLE001 — any database failure means not ready
            return JSONResponse(status_code=503, content={'status': 'unavailable', 'database': store.dialect}, headers={'Cache-Control': 'no-store'})
        return JSONResponse({'status': 'ready', 'database': store.dialect, 'schema_version': SCHEMA_VERSION}, headers={'Cache-Control': 'no-store'})

    @app.get('/api/auth/session')
    def session_info(http: Request):
        return {'mode': 'accounts' if settings['access'] == 'accounts' or store.has_users() else 'open', 'access': settings['access'], 'user': public(actor_of(http)), 'roles': list(ACCOUNT_ROLES), 'role_sets': list(ACCOUNT_ROLE_SETS),
                'identity_version': IDENTITY_VERSION, 'require_sign_in': bool(current_policy()['policy'].get('require_sign_in'))}

    @app.post('/api/auth/login')
    def login(body: LoginRequest, http: Request, response: Response):
        # 0.97.2 (R-02): failed attempts are bounded per account name (durable, in the audit log, across workers and tasks) and per
        # client address. A refused attempt checks no password and answers the same for known and unknown names.
        key, client = sign_in_key(body.username), sign_in_client(http)
        wait = sign_in_limiter.begin(key, lambda: store.sign_in_failures(key, sign_in_window_start()), client)
        if wait:
            # One audit entry per name and lockout, so repeated refused attempts cannot flood the append-only log.
            if sign_in_limiter.first_refusal(key, wait):
                store.audit(None, 'login_throttled', 'sign_in', key, {'username': body.username, 'client': client, 'retry_after_seconds': wait})
            raise HTTPException(429, f'Too many sign-in attempts. Try again in {max(1, -(-wait // 60))} minute(s).',
                                headers={'Retry-After': str(wait), 'Cache-Control': 'no-store'})
        try:
            user = store.user(username=body.username)
            # An unknown username costs the same password check as a known one, so timing does not reveal which accounts exist.
            valid = verify_password(user['password_hash'] if user else UNKNOWN_USER_HASH, body.password)
            if not user or user.get('disabled_at') or not valid:
                store.audit(None, 'login_failed', 'sign_in', key, {'username': body.username, 'client': client})
                sign_in_limiter.failed(client)
                raise HTTPException(401, 'Unknown user or wrong password.')
            set_session(response, user)
            store.audit(user, 'login', 'sign_in', key, {'client': client})
            return public(user)
        finally:
            sign_in_limiter.end(key)

    @app.post('/api/auth/logout')
    def logout(http: Request, response: Response):
        token = http.cookies.get(SESSION_COOKIE)
        if token:
            store.revoke_session(token_hash(token))
        if actor_of(http):
            audit(http, 'logout')
        response.delete_cookie(SESSION_COOKIE, path='/')
        return {'user': None}

    @app.get('/api/users')
    def users():
        return store.users()

    @app.post('/api/users', status_code=201)
    def create_user(body: UserCreate, http: Request):
        actor = actor_of(http)
        if actor or store.has_users():
            if not actor or not may_manage_accounts(actor['role']):
                raise HTTPException(403, 'Only an administrator can create accounts.')
            create = lambda: store.create_user(body.username, body.display_name, body.role, hash_password(body.password), created_by=actor['id'])
        elif settings['access'] == 'accounts':
            # 0.97.0 (E-01): no public first-account registration; the operator provisions it with scripts/create_admin.py.
            raise HTTPException(403, 'The first administrator is created on the server with scripts/create_admin.py.')
        elif 'approver' not in roles_of(body.role) and 'administrator' not in roles_of(body.role):
            raise HTTPException(422, 'The first account of a workspace must be an approver or an administrator.')
        else:
            # Local mode: the first account is created atomically, so two simultaneous requests cannot both create one. 0.99.1: it
            # always holds the administrator role (a first approver becomes approver,administrator) so the workspace can be administered.
            first_role = ','.join(dict.fromkeys(list(roles_of(body.role)) + ['administrator']))
            create = lambda: store.create_first_user(body.username, body.display_name, first_role, hash_password(body.password))
        try:
            user = create()
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        audit(http, 'user_created', 'user', user['id'], username=user['username'], role=user['role'])
        return public(user)

    @app.post('/api/users/{user_id}/disable')
    def disable_user(user_id: str, http: Request):
        actor = actor_of(http)
        if not actor or not may_manage_accounts(actor['role']):
            raise HTTPException(403, 'Only an administrator can disable accounts.')
        if actor['id'] == user_id:
            raise HTTPException(422, 'You cannot disable your own account.')
        user = store.disable_user(user_id)
        if user is None:
            raise HTTPException(404, 'Account not found.')
        audit(http, 'user_disabled', 'user', user_id, username=user['username'])
        return public(user)

    @app.post('/api/users/{user_id}/password')
    def change_password(user_id: str, body: PasswordChange, http: Request):
        actor = actor_of(http)
        user = store.user(user_id=user_id)
        if user is None:
            raise HTTPException(404, 'Account not found.')
        if actor and actor['id'] == user_id:
            if not body.current_password or not verify_password(user['password_hash'], body.current_password):
                raise HTTPException(403, 'The current password is wrong.')
        elif not actor or not may_manage_accounts(actor['role']):
            raise HTTPException(403, 'Only an administrator can reset another account\'s password.')
        store.set_password(user_id, hash_password(body.password))
        audit(http, 'password_changed', 'user', user_id, username=user['username'], by_self=bool(actor and actor['id'] == user_id))
        return {'ok': True}

    @app.get('/api/audit')
    def audit_log(http: Request, limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0),
                  record_type: str | None = None, record_id: str | None = None):
        return store.audit_log(limit, offset, record_type, record_id, hidden=hidden_for(http))

    @app.get('/api/policy')
    def policy_info():
        rec = current_policy()
        return {**rec, 'options': {k: list(v) for k, v in POLICY_OPTIONS.items()}, 'basis_fields': list(BASIS_FIELDS), 'default': dict(DEFAULT_POLICY),
                'revisions': len(store.policy_history()), 'policy_version': POLICY_VERSION}

    @app.get('/api/policy/history')
    def policy_history():
        return store.policy_history()

    @app.put('/api/policy')
    def set_policy(body: PolicyDocument, http: Request):
        actor = actor_of(http)
        if store.has_users() and (not actor or not may_manage_accounts(actor['role'])):
            raise HTTPException(403, 'Only an administrator can change the workspace policy.')
        rec = store.set_policy(body.model_dump(), created_by=actor['display_name'] if actor else 'open workspace')
        audit(http, 'policy_updated', 'policy', rec['id'], sequence=rec['sequence'], name=body.name)
        return rec

    @app.post('/api/policy/check')
    def policy_check(request: ReviewFlagsRequest):
        calc = validated_calculation(request.calculation)
        return policy_checks(calc.model_dump(), request.basis or {})

    # ---- guided solution selection (0.88.0)
    @app.post('/api/solution-guide')
    def solution_guide(declaration: SolutionDeclaration):
        from .ffs.solution_guide import guide
        return guide(declaration.model_dump())

    # ---- assessment finder (0.99.27, EDR-H66): the catalog and deterministic search; read-only, no model call
    @app.get('/api/finder')
    def finder_catalog():
        from .finder import public_catalog
        from .finder_model import status
        return {**public_catalog(), 'interpretation': status()}

    # 0.99.29 (EDR-H68): the model reads a description and proposes facts for the user to confirm; off unless FFS_FINDER_MODEL is set,
    # and every refusal or failure leaves ordinary search working (backend/finder_model.py).
    @app.post('/api/finder/interpret')
    def finder_interpret(body: FinderInterpret, http: Request):
        return app.state.finder_interpreter.interpret(body.query, body.facts.model_dump(exclude_none=True), actor_of(http))

    @app.post('/api/finder/search')
    def finder_search(body: FinderSearch):
        from .finder import search
        return search(body.query, body.facts.model_dump(exclude_none=True), body.limit)

    # ---- materials library (0.86.0)
    @app.get('/api/library/groups')
    def library_groups():
        return {'groups': material_groups(), 'equation': TABLE_2E7['equation'], 'transcription': TABLE_2E7['transcription'],
                'temperature_range_note': TABLE_2E7['temperature_range_note'], 'library_version': LIBRARY_VERSION}

    def library_actor(http):
        actor = actor_of(http)
        return actor['display_name'] if actor else 'open workspace'

    def validate_material(body):
        if body.material_group is not None and body.material_group not in {g['key'] for g in material_groups()}:
            raise HTTPException(422, f'Unknown Table 2E.7 material group: {body.material_group}.')
        if body.material_group is None and body.yield_rt is None:
            raise HTTPException(422, 'A material needs a Table 2E.7 group or a specification minimum yield strength.')

    @app.get('/api/library/materials')
    def library_materials(include_retired: bool = False):
        return store.library_items('material', include_retired)

    @app.post('/api/library/materials', status_code=201)
    def create_material(body: MaterialCreate, http: Request):
        validate_material(body)
        item = store.add_library_item('material', body.model_dump(), created_by=library_actor(http))
        audit(http, 'library_material_created', 'material', item['id'], name=body.name)
        return item

    @app.get('/api/library/materials/{item_id}')
    def library_material(item_id: str):
        return {**store.library_item('material', item_id), 'revisions': store.library_revisions('material', item_id)}

    @app.post('/api/library/materials/{item_id}', status_code=201)
    def revise_material(item_id: str, body: MaterialCreate, http: Request):
        validate_material(body)
        item = store.add_library_item('material', body.model_dump(), created_by=library_actor(http), item_id=item_id)
        audit(http, 'library_material_revised', 'material', item_id, revision=item['revision'])
        return item

    @app.post('/api/library/materials/{item_id}/retire')
    def retire_material(item_id: str, http: Request):
        current = store.library_item('material', item_id)
        payload = {k: v for k, v in current.items() if k not in ('id', 'kind', 'revision', 'created_at', 'created_by', 'retired')}
        item = store.add_library_item('material', payload, created_by=library_actor(http), item_id=item_id, retired=True)
        audit(http, 'library_material_retired', 'material', item_id, revision=item['revision'])
        return item

    @app.post('/api/library/materials/{item_id}/strength')
    def material_strength(item_id: str, query: StrengthQuery, revision: int | None = None):
        """The library material's yield, tensile (and modulus) at a temperature in the request's unit system, with provenance text."""
        m = store.library_item('material', item_id, revision)
        convert = 1.0 if m['unit_system'] == query.unit_system else (6.894757 if query.unit_system == 'SI' else 1/6.894757)   # psi <-> MPa (US: psi, SI: MPa)
        y_rt = m['yield_rt']*convert if m.get('yield_rt') else None
        u_rt = m['tensile_rt']*convert if m.get('tensile_rt') else None
        strength = None
        if m.get('material_group'):
            try:
                strength = strength_2e7(m['material_group'], query.temperature, query.unit_system, y_rt, u_rt)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            yield_t, tensile_t = strength['yield_strength'], strength['tensile_strength']
        else:
            yield_t, tensile_t = y_rt, u_rt
        if yield_t is None:
            raise HTTPException(422, 'The material records no yield strength.')
        provenance = provenance_text(m, strength)
        if not strength:
            provenance += ' · specification minimums at room temperature applied without temperature correction (no Table 2E.7 group)'
        return {'library_id': m['id'], 'revision': m['revision'], 'name': m['name'], 'specification': m.get('specification') or '',
                'material_group': m.get('material_group'), 'material_class': m.get('material_class') or 'unknown',
                'temperature': query.temperature, 'unit_system': query.unit_system, 'yield_strength': yield_t, 'tensile_strength': tensile_t,
                'modulus': m['modulus']*convert if m.get('modulus') else None, 'provenance': provenance, 'table_2e7': strength}

    @app.get('/api/library/weld-procedures')
    def library_weld_procedures(include_retired: bool = False):
        return store.library_items('weld_procedure', include_retired)

    @app.post('/api/library/weld-procedures', status_code=201)
    def create_weld_procedure(body: WeldProcedureCreate, http: Request):
        item = store.add_library_item('weld_procedure', body.model_dump(), created_by=library_actor(http))
        audit(http, 'library_weld_procedure_created', 'weld_procedure', item['id'], name=body.name)
        return item

    @app.get('/api/library/weld-procedures/{item_id}')
    def library_weld_procedure(item_id: str):
        return {**store.library_item('weld_procedure', item_id), 'revisions': store.library_revisions('weld_procedure', item_id)}

    @app.post('/api/library/weld-procedures/{item_id}', status_code=201)
    def revise_weld_procedure(item_id: str, body: WeldProcedureCreate, http: Request):
        item = store.add_library_item('weld_procedure', body.model_dump(), created_by=library_actor(http), item_id=item_id)
        audit(http, 'library_weld_procedure_revised', 'weld_procedure', item_id, revision=item['revision'])
        return item

    # ---- own assessment templates (0.95.0, EDR-H32)
    @app.get('/api/templates')
    def assessment_templates(include_retired: bool = False):
        from .templates import route_check       # 0.99.42 (R-60, EDR-H83): reconciled on reading, stored revisions unchanged
        return [{**t, 'route_check': route_check(t)} for t in store.library_items(TEMPLATE_KIND, include_retired)]

    @app.post('/api/templates', status_code=201)
    def create_assessment_template(body: TemplateCreate, http: Request):
        try:
            doc = build_template(body.model_dump())
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        item = store.add_library_item(TEMPLATE_KIND, doc, created_by=library_actor(http))
        audit(http, 'template_created', TEMPLATE_KIND, item['id'], name=body.name)
        return item

    @app.get('/api/templates/{item_id}')
    def assessment_template(item_id: str):
        from .templates import route_check
        item = store.library_item(TEMPLATE_KIND, item_id)
        return {**item, 'route_check': route_check(item), 'revisions': store.library_revisions(TEMPLATE_KIND, item_id)}

    @app.post('/api/templates/{item_id}/retire')
    def retire_assessment_template(item_id: str, http: Request):
        current = store.library_item(TEMPLATE_KIND, item_id)
        payload = {k: v for k, v in current.items() if k not in ('id', 'kind', 'revision', 'created_at', 'created_by', 'retired')}
        item = store.add_library_item(TEMPLATE_KIND, payload, created_by=library_actor(http), item_id=item_id, retired=True)
        audit(http, 'template_retired', TEMPLATE_KIND, item_id, revision=item['revision'])
        return item

    @app.post('/api/library/weld-procedures/{item_id}/retire')
    def retire_weld_procedure(item_id: str, http: Request):
        current = store.library_item('weld_procedure', item_id)
        payload = {k: v for k, v in current.items() if k not in ('id', 'kind', 'revision', 'created_at', 'created_by', 'retired')}
        item = store.add_library_item('weld_procedure', payload, created_by=library_actor(http), item_id=item_id, retired=True)
        audit(http, 'library_weld_procedure_retired', 'weld_procedure', item_id, revision=item['revision'])
        return item

    @app.get("/api/catalog")
    def catalog():
        return {"examples": list_examples(), "families": list_families(), "annexes": ANNEXES,
                "governing_source": dict(GOVERNING_SOURCE),
                "coverage": coverage_summary(),
                "demethanizer_cases": demethanizer_inventory(),
                "study_options": {"version": STUDY_VERSION, "min_cases": MIN_CASES, "max_cases": MAX_CASES,
                                  "archive_version": ARCHIVE_VERSION},
                "applicability_register": {"version": REGISTER_VERSION, "reviews": REVIEW_RULES, "declarations": DECLARATION_FIELDS, "numeric_declarations": NUMERIC_DECLARATIONS},
                "reference_curve": [[i/100, fad_ordinate(i/100)] for i in range(101)],
                "datasheet_fields": datasheet_fields()}

    @app.get('/api/coverage')
    def list_coverage(area: Literal['9','9A','9B','9C','9D','9E','9F'] | None = None,
                      kind: Literal['clause','equation','table','figure','solution'] | None = None,
                      offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200)):
        return coverage_page(area, kind, offset, limit)

    @app.get('/api/coverage/export')
    def export_coverage():
        return JSONResponse(coverage_export(), headers={'Content-Disposition': 'attachment; filename="part9-af-coverage-2021.json"'})

    @app.post('/api/applicability')
    def applicability(request: CalculationRequest):
        return evaluate_applicability(request)

    # 0.99.37 (UI-003, EDR-H77): which load-case fields the route consumes and where each goes, for the Load cases form
    @app.post('/api/load-case-fields')
    def case_fields(request: CalculationRequest):
        from .ffs.engine import load_case_fields
        try:
            return load_case_fields(request.model_copy(update={'load_cases': None, 'remaining_life': None}), calculate)
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            raise HTTPException(422, str(exc))

    @app.post('/api/crack-opening-area')
    def coa(request: CrackOpeningAreaRequest):
        # Stateless Annex 9E calculator; nothing is stored. Leak rate and LBB are not evaluated.
        try:
            return with_fingerprint('coa', {**crack_opening_area(request, request.unit_system), 'request': request.model_dump(),
                    'disposition': 'not_evaluated'})
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/stress-analysis')
    def stress_analysis_tool(request: StressAnalysisRequest):
        # Stateless Annex 9B.2 / 9C.2 helpers (0.98.4); nothing is stored and nothing is evaluated.
        from .ffs.stress_analysis import stress_analysis
        try:
            return with_fingerprint('stress_analysis', {**stress_analysis(request), 'request': request.model_dump(), 'disposition': 'not_evaluated'})
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/charpy-toughness')
    def charpy_toughness_tool(request: CharpyToughnessRequest):
        # Stateless Annex 9F.2 / 9F.3 helpers (0.98.15); nothing is stored and nothing is evaluated.
        from .ffs.charpy_9f import charpy_toughness
        try:
            return with_fingerprint('charpy', {**charpy_toughness(request), 'request': request.model_dump()})
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/toughness-estimation')
    def toughness_estimation_tool(request: ToughnessEstimationRequest):
        # Stateless Annex 9F.4 helpers (0.98.16); nothing is stored and nothing is evaluated.
        from .ffs.toughness_9f4 import toughness_estimation
        try:
            return with_fingerprint('estimation', {**toughness_estimation(request), 'request': request.model_dump()})
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/growth-laws')
    def growth_laws_tool(request: GrowthLawsRequest):
        # Stateless Annex 9F.5 helpers (0.98.17); nothing is stored and nothing is evaluated.
        from .ffs.growth_laws_9f5 import growth_laws
        try:
            return with_fingerprint('laws', {**growth_laws(request), 'request': request.model_dump()})
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/infinite-crack')
    def infinite(request: InfiniteCrackRequest):
        # Stateless KCSCLL1/RCSCLL1 calculation; nothing is stored and no disposition is issued.
        try:
            return with_fingerprint('infinite', {**infinite_crack(request), 'request': request.model_dump()})
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get('/api/crack-growth/presets')
    def growth_presets():
        return GROWTH_PRESETS

    @app.post('/api/crack-growth')
    def growth(request: CrackGrowthRequest):
        # Stateless fatigue growth run; nothing is stored and no remaining-life acceptance is concluded.
        try:
            return with_fingerprint('growth', crack_growth(request))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/through-wall')
    def through_wall_crack(request: ThroughWallRequest):
        # Stateless KCTCL/RCTCL calculation; nothing is stored and no FFS disposition is concluded.
        try:
            return with_fingerprint('through_wall', {**through_wall(request), 'request': request.model_dump()})
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/leak-before-break')
    def leak_before_break(request: LbbRequest):
        # Stateless 9.5.2 numerical steps; STEP 1, leak rate, detectability and the 9.5.2.2 limitations are not evaluated.
        try:
            return with_fingerprint('lbb', {**lbb(request), 'request': request.model_dump()})
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/rainflow')
    def rainflow_count(request: RainflowRequest):
        # Annex 14C.3.1 rainflow counting of a uniaxial history; stateless.
        try:
            return rainflow(request.values)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/multiple-flaws')
    def multiple_flaws(request: MultipleFlawPreview):
        # Read-only 9.3.6.5 grouping preview; nothing is stored.
        return evaluate_flaw_group(request.flaws, request.unit_system)

    @app.post('/api/characterization')
    def characterization(request: CharacterizationPreview):
        # Read-only preview of 9.3.6 dimensions; nothing is stored or calculated.
        try:
            return characterize(request.characterization, request.thickness, 'mm' if request.unit_system == 'SI' else 'in')
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/studies/preview')
    def study_preview(request: StudyRequest):
        return preview_study(request)

    @app.post('/api/studies', status_code=201, responses={200: {'description': 'Identical save retry'}})
    def archive_study(request: SaveStudyRequest, response: Response, http: Request):
        project_guard(http, request.project_id, 'write')
        if request.source_study_id:
            record_guard(http, 'study', request.source_study_id, 'read', missing='Source study not found.')
        record, created = save_study(store, request, audit=save_audit(http, 'study_saved', name=request.study.name))
        response.status_code = 201 if created else 200
        return record

    @app.get('/api/studies')
    def saved_studies(http: Request, project_id: str | None = Query(default=None, min_length=1, max_length=100),
                      limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0)):
        project_guard(http, project_id, 'read')
        return store.studies(project_id, limit, offset, hidden=hidden_for(http))

    @app.get('/api/studies/{study_id}')
    def saved_study(study_id: str, http: Request):
        record_guard(http, 'study', study_id, 'read')
        return store.study(study_id)

    @app.get('/api/studies/{study_id}/report', response_class=HTMLResponse)
    def saved_study_report(study_id: str, http: Request, issuance: str | None = None):
        record_guard(http, 'study', study_id, 'read')
        record = store.study(study_id)
        report_policy('study', study_id, store.current_review('study', study_id))
        try:
            iss, rendition = issuance_for('study', study_id, issuance)
            return HTMLResponse(render_study_report(record, review=store.current_review('study', study_id), comments=store.comments('study', study_id),
                                                    saved_by=store.saved_by('study', study_id), issuance=iss, rendition=rendition), headers=REPORT_HEADERS)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/api/calculate")
    def run(request: CalculationRequest):
        try:
            return calculate(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except OverflowError as exc:
            raise HTTPException(422, "Inputs exceed the supported numerical range.") from exc

    @app.post("/api/assessments", status_code=201)
    def save(request: SaveRequest, http: Request):
        calc_request = CalculationRequest.model_validate(request.model_dump(exclude={'name'}))
        refuse_if_policy_blocks(calc_request.model_dump(), {}, http)
        return store.save(request.name, calc_request.model_dump(), run(calc_request), audit=save_audit(http, 'run_saved', name=request.name))

    @app.get("/api/assessments")
    def history(http: Request):
        rows = store.list(hidden=hidden_for(http))
        for row in rows:
            record = store.get(row['id'])
            row['review_flags'] = review_flags(record.get('request') or {}, (record.get('context') or {}).get('basis') or {}) if record else []
            current = store.current_review('assessment', row['id'])
            row['review_state'] = current['state'] if current else 'unreviewed'
        return rows

    def saved_with_accounts(record_type, record_id):
        """0.98.1 (Codex R-06): a record saved after the first account existed must carry its author; one that does not fails closed."""
        first = store.first_account_at()
        created = store.record_created_at(record_type, record_id)
        return bool(first and created and created >= first)

    def flags_for_record(record_type, record_id):
        if record_type == 'assessment':
            record = store.get(record_id)
            return review_flags(record.get('request') or {}, (record.get('context') or {}).get('basis') or {}) if record else []
        return []   # tool runs and studies carry no STEP flags yet (0.81.0 scope)

    @app.get('/api/reviews/{record_type}/{record_id}')
    def reviews_for(record_type: str, record_id: str, http: Request):
        if record_type not in RECORD_TYPES or not store.record_exists(record_type, record_id):
            raise HTTPException(404, 'Record not found.')
        record_guard(http, record_type, record_id, 'read', missing='Record not found.')
        history = store.reviews(record_type, record_id)
        current = history[-1] if history else unreviewed()
        # 0.98.0 (E-04): the independence rule in force and whether the signed-in account saved this record.
        actor, author = actor_of(http), store.author_user_id(record_type, record_id)
        rule = independence_rule(current_policy()['policy'])
        independence = {'rule': rule, 'title': INDEPENDENCE_TITLES[rule], 'author_user_id': author, 'saved_by': store.saved_by(record_type, record_id),
                        'self': bool(actor and author and actor['id'] == author), 'verifiable': bool(actor and author)}
        return {'record_type': record_type, 'record_id': record_id, 'current': current, 'history': history,
                'open_flags': flags_for_record(record_type, record_id), 'states': list(STATES), 'dispositions': list(DISPOSITIONS), 'roles': list(ROLES),
                'independence': independence}

    @app.post('/api/reviews/{record_type}/{record_id}', status_code=201)
    def add_review(record_type: str, record_id: str, request: ReviewCreate, http: Request):
        if record_type not in RECORD_TYPES or not store.record_exists(record_type, record_id):
            raise HTTPException(404, 'Record not found.')
        record_guard(http, record_type, record_id, review_need(request.state), missing='Record not found.')
        actor = actor_of(http)
        if actor and not may_review(actor['role'], request.state):
            raise HTTPException(403, f'A {actor["role"]} cannot record the outcome "{request.state}"; only an approver accepts, reviewers and approvers review or return'
                                     + (' (an administrator alone has no engineering review authority).' if 'administrator' in roles_of(actor['role']) else '.'))
        policy = current_policy()['policy']
        history = store.reviews(record_type, record_id)
        try:   # 0.98.0 (E-04): the account that saved the record cannot review or accept it; the stricter rule also needs a checker.
            independence = check_independence(independence_rule(policy), request.state, actor, store.author_user_id(record_type, record_id),
                                              history, policy.get('name', ''), author_required=saved_with_accounts(record_type, record_id))
        except ValueError as exc:
            raise HTTPException(403, str(exc)) from exc
        flags = flags_for_record(record_type, record_id)
        if request.state == 'accepted' and record_type == 'assessment':
            message = acceptance_refusal(current_policy()['policy'], (load(record_id).get('context') or {}).get('basis') or {})
            if message:
                raise HTTPException(422, message)
        if request.state == 'accepted' and current_policy()['policy'].get('accept_with_open_comments') == 'block':
            open_threads = comment_summary(store.comments(record_type, record_id))['open']
            if open_threads:
                raise HTTPException(422, f'Workspace policy "{current_policy()["policy"]["name"]}" does not accept a record with open comment threads ({open_threads} open); resolve them first.')
        try:
            dispositions = validate_review(request.state, [d.model_dump() for d in request.dispositions], flags)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        payload = {'state': request.state, 'reviewer_name': actor['display_name'] if actor else request.reviewer_name,
                   'reviewer_role': engineering_role(actor['role']) if actor else request.reviewer_role, 'notes': request.notes,
                   'dispositions': dispositions, 'open_flags': [f['code'] for f in flags], 'independence': independence, 'review_version': REVIEW_VERSION}
        if actor:
            payload['user_id'] = actor['id']
        review = store.add_review(record_type, record_id, payload)
        audit(http, 'review_added', record_type, record_id, state=request.state, independence=independence['rule'], independence_verified=independence['verified'])
        return review

    @app.get('/api/comments/{record_type}/{record_id}')
    def comments_for(record_type: str, record_id: str, http: Request):
        if record_type not in RECORD_TYPES or not store.record_exists(record_type, record_id):
            raise HTTPException(404, 'Record not found.')
        record_guard(http, record_type, record_id, 'read', missing='Record not found.')
        comments = store.comments(record_type, record_id)
        return {'record_type': record_type, 'record_id': record_id, 'comments': comments, 'threads': comment_threads(comments),
                'summary': comment_summary(comments), 'roles': list(ROLES)}

    @app.post('/api/comments/{record_type}/{record_id}', status_code=201)
    def add_comment(record_type: str, record_id: str, request: CommentCreate, http: Request):
        if record_type not in RECORD_TYPES or not store.record_exists(record_type, record_id):
            raise HTTPException(404, 'Record not found.')
        record_guard(http, record_type, record_id, 'comment', missing='Record not found.')
        if request.parent_id and request.resolves:
            raise HTTPException(422, 'A comment either replies to a parent or resolves a thread, not both.')
        actor = actor_of(http)
        payload = {**request.model_dump(), 'comment_version': '1.0.0'}
        if actor:
            payload.update(author_name=actor['display_name'], author_role=engineering_role(actor['role']), user_id=actor['id'])
        try:
            comment = store.add_comment(record_type, record_id, payload)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        audit(http, 'comment_added', record_type, record_id, anchor_step=request.anchor_step, sequence=comment['sequence'])
        return comment

    @app.get("/api/assessments/{assessment_id}")
    def load_record(assessment_id: str, http: Request):
        record_guard(http, 'assessment', assessment_id, 'read')
        return load(assessment_id)

    def load(assessment_id):
        result = store.get(assessment_id)
        if result is None:
            raise HTTPException(404, "Assessment not found.")
        return result

    @app.get("/api/assessments/{assessment_id}/review-flags")
    def load_review_flags(assessment_id: str, http: Request):
        record_guard(http, 'assessment', assessment_id, 'read')
        record = store.get(assessment_id)
        if record is None:
            raise HTTPException(404, "Assessment not found.")
        return {'id': assessment_id, 'review_flags': review_flags(record.get('request') or {}, (record.get('context') or {}).get('basis') or {})}

    @app.post('/api/review-flags')
    def review_flags_for(request: ReviewFlagsRequest):
        calc = validated_calculation(request.calculation)
        return {'review_flags': review_flags(calc.model_dump(), request.basis or {}), 'record_version': '1.0.0'}

    @app.post('/api/datasheet')
    def datasheet_for(request: ReviewFlagsRequest):
        """0.99.16 (EDR-H55): the Table 9.1 datasheet completeness and the values the calculation carries."""
        from .datasheet import calculation_rows, check as datasheet_check
        calc = validated_calculation(request.calculation).model_dump()
        from pydantic import ValidationError
        from .workspace_models import AssessmentBasis
        try:
            basis = AssessmentBasis.model_validate(request.basis or {}).model_dump()
        except ValidationError as exc:
            raise HTTPException(422, str(exc.errors()[0].get('msg', exc))[:300])
        from .remediation import plans
        return {**datasheet_check(calc, basis), 'from_calculation': [{'label': l, 'value': v, 'clause': c} for l, v, c in calculation_rows(calc, None, None)],
                'remediation': plans(calc, None, basis)}

    # ---- Issuance (0.99.0, review-and-issuance design §6, EDR-H39) ----
    def record_of(record_type, record_id):
        return load(record_id) if record_type == 'assessment' else store.tool_run(record_id) if record_type == 'tool_run' else store.study(record_id)

    def issuance_snapshot(record_type, record_id):
        """0.99.2 (Codex R-12): everything a package is rendered from and bound to, read once."""
        return {'record': record_of(record_type, record_id), 'review': store.current_review(record_type, record_id), 'history': store.reviews(record_type, record_id),
                'comments': store.comments(record_type, record_id), 'saved_by': store.saved_by(record_type, record_id), 'policy_record': current_policy(),
                'author_user_id': store.author_user_id(record_type, record_id), 'issuances': store.issuances(record_type, record_id)}

    def render_package(record_type, record_id, issuance, rendition=None, snapshot=None):
        """The package HTML of a record as issued (`rendition` None) or as a later print of it, rendered from one snapshot."""
        snap = snapshot or issuance_snapshot(record_type, record_id)
        review, comments, saved_by, record = snap['review'], snap['comments'], snap['saved_by'], snap['record']
        if record_type == 'assessment':
            rec = snap['policy_record']
            policy = {**{'policy_name': rec['policy']['name'], 'sequence': rec['sequence'], 'checks': evaluate_policy(rec['policy'], record.get('request') or {}, (record.get('context') or {}).get('basis') or {})},
                      'print_unaccepted': rec['policy'].get('print_unaccepted')}
            policy['blocking'] = [c['id'] for c in policy_blocking(policy['checks'])]
            return render_engineering_report(record, review=review, history=snap['history'], comments=comments, saved_by=saved_by,
                                             policy=policy, issuance=issuance, rendition=rendition)
        if record_type == 'tool_run':
            return tool_run_report(record, review=review, comments=comments, saved_by=saved_by, issuance=issuance, rendition=rendition)
        return render_study_report(record, review=review, comments=comments, saved_by=saved_by, issuance=issuance, rendition=rendition)

    def issuance_for(record_type, record_id, issuance_id=None):
        """(issuance with supersession, rendition check) for the latest issuance of a record, or for `issuance_id`; (None, None) when none."""
        rows = with_supersession(store.issuances(record_type, record_id))
        if not rows:
            return None, None
        if issuance_id is not None:
            chosen = next((r for r in rows if r['id'] == issuance_id), None)
            if chosen is None:
                raise HTTPException(404, 'Issuance not found for this record.')
        else:
            chosen = rows[-1]
        as_issued = render_package(record_type, record_id, {**chosen, 'superseded_by': None}).encode('utf-8')
        identical = hashlib.sha256(as_issued).hexdigest() == chosen['html_sha256']
        return chosen, {'identical': identical, 'issued_sha256': chosen['html_sha256'], 'rendered_sha256': hashlib.sha256(as_issued).hexdigest(),
                        'statement': ('A re-render of the issued package under the current template, policy and data is byte-identical to the issued package.' if identical
                                      else 'A re-render of the issued package differs from the issued bytes: the template, the policy revision or the stored data changed after issuance.')}

    def record_fingerprint(record_type, record_id):
        if record_type == 'assessment':
            return load(record_id)['result']['input_hash']
        if record_type == 'tool_run':
            rec = store.tool_run(record_id)
            return rec.get('fingerprint') or (rec.get('result') or {}).get('fingerprint') or rec.get('save_request_hash')
        rec = store.study(record_id)
        return (rec.get('preview') or {}).get('fingerprint') or rec.get('save_request_hash')

    def record_label(record_type, record_id):
        if record_type == 'assessment':
            return load(record_id)['name']
        if record_type == 'tool_run':
            return store.tool_run(record_id).get('title')
        return store.study(record_id)['preview']['name']

    def record_basis(record_type, record_id):
        if record_type == 'assessment':
            return (load(record_id).get('context') or {}).get('basis') or {}
        return {}

    def record_template(record_type):
        return {'assessment': ENGINEERING_REPORT_VERSION, 'tool_run': TOOL_REPORT_VERSION, 'study': STUDY_REPORT_VERSION}[record_type]

    @app.get('/api/issuances/{record_type}/{record_id}')
    def issuances_for(record_type: str, record_id: str, http: Request):
        if record_type not in RECORD_TYPES or not store.record_exists(record_type, record_id):
            raise HTTPException(404, 'Record not found.')
        record_guard(http, record_type, record_id, 'read', missing='Record not found.')
        rows = with_supersession(store.issuances(record_type, record_id))
        latest, rendition = issuance_for(record_type, record_id) if rows else (None, None)
        return {'record_type': record_type, 'record_id': record_id, 'issuances': rows, 'current': latest, 'rendition': rendition,
                'conclusions': [{'code': c, 'title': CONCLUSION_TITLES[c]} for c in ISSUANCE_CONCLUSIONS], 'issuance_version': ISSUANCE_VERSION}

    @app.post('/api/issuances/{record_type}/{record_id}', status_code=201)
    def add_issuance(record_type: str, record_id: str, request: IssuanceCreate, http: Request):
        if record_type not in RECORD_TYPES or not store.record_exists(record_type, record_id):
            raise HTTPException(404, 'Record not found.')
        record_guard(http, record_type, record_id, 'review', missing='Record not found.')
        actor = actor_of(http)
        if actor is None and not request.issuer_name:
            raise HTTPException(422, 'An open workspace needs the issuer name.')
        snap = issuance_snapshot(record_type, record_id)                      # 0.99.2 (R-12): one snapshot for eligibility, binding and rendering
        policy_record = snap['policy_record']
        policy = policy_record['policy']
        rule = independence_rule(policy)
        review, history = snap['review'], snap['history']
        comments_summary = comment_summary(snap['comments'])
        try:
            acceptance = issuance_check(review, history, actor, snap['author_user_id'], rule, policy, comments_summary,
                                        author_required=saved_with_accounts(record_type, record_id))      # R-18: the R-06 backstop
        except ValueError as exc:
            status = 409 if 'Only an accepted' in str(exc) else 403 if ('cannot issue' in str(exc) or 'You saved' in str(exc) or 'no author attribution' in str(exc)) else 422
            raise HTTPException(status, str(exc)) from exc
        rows = snap['issuances']
        current_id = rows[-1]['id'] if rows else None
        if request.supersedes is not None:
            if not any(r['id'] == request.supersedes for r in rows):
                raise HTTPException(404, 'The issuance to supersede does not belong to this record.')
            if request.supersedes != current_id:                             # R-13: only the current package can be superseded
                raise HTTPException(409, f'Issuance {request.supersedes[:8].upper()} is not the current package of this record; supersede the current one '
                                         f'({current_id[:8].upper()}) and state the reason.')
            if not request.supersede_reason:
                raise HTTPException(422, 'Superseding an issuance needs the reason.')
        elif rows:
            raise HTTPException(422, 'This record already has an issuance; name it in "supersedes" with the reason to issue again.')
        record = snap['record']
        basis = (record.get('context') or {}).get('basis') or {} if record_type == 'assessment' else {}
        checks = evaluate_policy(policy, record.get('request') or {}, basis) if record_type == 'assessment' else []
        issuance_id, created_at = str(uuid4()), now_iso()
        body = issuance_payload(record_type=record_type, record_id=record_id, record_label=record_label(record_type, record_id), fingerprint=record_fingerprint(record_type, record_id),
                                versions=development_versions(), template_version=record_template(record_type), acceptance=acceptance, policy_record=policy_record,
                                policy_checks=checks, comments_summary=comments_summary, basis=basis, actor=actor, issuer_name=actor['display_name'] if actor else request.issuer_name,
                                firm_reference=request.firm_reference, conclusion=request.conclusion, conclusion_text=request.conclusion_text,
                                independence=issuance_independence(actor, snap['author_user_id'], rule),
                                supersedes=request.supersedes, supersede_reason=request.supersede_reason,
                                archived=archived_provenance(record_type, record))                    # R-14: the record's own provenance
        body.update(id=issuance_id, created_at=created_at)
        html = render_package(record_type, record_id, {**body, 'superseded_by': None}, snapshot=snap).encode('utf-8')
        files = {'html': html}
        try:
            files['pdf'] = html_to_pdf(html.decode('utf-8'))
            body['pdf_note'] = None
        except PdfUnavailable as exc:
            body['pdf_note'] = str(exc)                                      # recorded in the row only; never in the package bytes (R-15)
        body['pdf_sha256'] = hashlib.sha256(files['pdf']).hexdigest() if 'pdf' in files else None
        if sum(len(v) for v in files.values()) > MAX_PACKAGE_BYTES:
            raise HTTPException(413, 'The issued package exceeds the stored-package size limit.')
        expect = {'review_sequence': acceptance['accepted_sequence'] if (review or {}).get('sequence') is None else review['sequence'],
                  'comments_count': comments_summary['count'], 'policy_sequence': policy_record.get('sequence') if policy_record.get('source') != 'default' else None,
                  'supersedes': current_id}
        try:
            row = store.add_issuance(record_type, record_id, body, files, expect=expect,
                                     audit=save_audit(http, 'issuance_created', issuance_id=issuance_id, conclusion=request.conclusion,
                                                      supersedes=request.supersedes, independence=body['independence']['statement']))
        except IssuanceConflict as exc:
            raise HTTPException(409, str(exc)) from exc
        except Exception as exc:                                             # the unique sequence index (schema 13) under a concurrent first issuance
            if 'issuances_record_sequence_idx' in str(exc) or 'UNIQUE' in str(exc).upper():
                raise HTTPException(409, 'Another issuance of this record was committed first; nothing was issued. Reload and issue again.') from exc
            raise
        return {**row, 'superseded_by': None, 'current': True}

    def issued_guard(http, issuance_id, missing):
        issued = store.issuance(issuance_id)
        if issued is not None and issued.get('record_type') in RECORD_TYPES:
            record_guard(http, issued['record_type'], issued['record_id'], 'read', missing=missing)

    @app.get('/api/issued/{issuance_id}/package.html', response_class=HTMLResponse)
    def issuance_package_html(issuance_id: str, http: Request):
        issued_guard(http, issuance_id, 'Issuance not found.')
        stored = store.issuance_file(issuance_id, 'html')
        if stored is None:
            raise HTTPException(404, 'Issuance not found.')
        return Response(content=stored[1], media_type='text/html; charset=utf-8', headers={**REPORT_HEADERS, 'X-Issuance-SHA256': stored[0]})

    @app.get('/api/issued/{issuance_id}/package.pdf')
    def issuance_package_pdf(issuance_id: str, http: Request):
        issued_guard(http, issuance_id, 'No PDF was produced for this issuance (the renderer was unavailable at issuance), or the issuance does not exist.')
        stored = store.issuance_file(issuance_id, 'pdf')
        if stored is None:
            raise HTTPException(404, 'No PDF was produced for this issuance (the renderer was unavailable at issuance), or the issuance does not exist.')
        return Response(content=stored[1], media_type='application/pdf', headers={'Content-Disposition': f'inline; filename="issued-{issuance_id[:8]}.pdf"',
                                                                                 'X-Content-Type-Options': 'nosniff', 'X-Issuance-SHA256': stored[0]})

    @app.get('/api/assessments/{assessment_id}/report', response_class=HTMLResponse)
    def report(assessment_id: str, http: Request, issuance: str | None = None):
        record_guard(http, 'assessment', assessment_id, 'read')
        report_policy('assessment', assessment_id, store.current_review('assessment', assessment_id))
        iss, rendition = issuance_for('assessment', assessment_id, issuance)
        return HTMLResponse(render_report(load(assessment_id), review=store.current_review('assessment', assessment_id), comments=store.comments('assessment', assessment_id),
                                          saved_by=store.saved_by('assessment', assessment_id), issuance=iss, rendition=rendition), headers=REPORT_HEADERS)

    @app.get('/api/assessments/{assessment_id}/engineering-report', response_class=HTMLResponse)
    def engineering_report(assessment_id: str, http: Request, issuance: str | None = None):
        record_guard(http, 'assessment', assessment_id, 'read')
        record = load(assessment_id)
        review = store.current_review('assessment', assessment_id)
        rec = report_policy('assessment', assessment_id, review)
        policy = {**policy_checks(record.get('request') or {}, (record.get('context') or {}).get('basis') or {}), 'print_unaccepted': rec['policy']['print_unaccepted']}
        iss, rendition = issuance_for('assessment', assessment_id, issuance)
        return HTMLResponse(render_engineering_report(record, review=review, history=store.reviews('assessment', assessment_id), comments=store.comments('assessment', assessment_id),
                                                      saved_by=store.saved_by('assessment', assessment_id), policy=policy, issuance=iss, rendition=rendition), headers=REPORT_HEADERS)

    @app.post('/api/circumferential-crack')
    def circumferential_crack(request: CircumferentialRequest):
        from .ffs.circumferential import circumferential
        try:
            result = circumferential(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        names = {'deepest': ('Deepest', 'square', '#3b78b5'), 'tip_0': ('Tip φ = 0', 'triangle', '#9bc23c'), 'tip_pi': ('Tip φ = π', 'cross', '#c46a3a')}
        result['fad_svg'] = fad_chart([{'label': names[p['position']][0], 'marker': names[p['position']][1], 'color': names[p['position']][2],
                                        'points': [(result['lr'], p['fad']['kr'], None)]} for p in result['points']],
                                      lr_max=result['lr_max'], title='Circumferential crack FAD')
        figure = figure_payload(figure_selection(method=result['solution'].split(' ')[0], orientation='circumferential',
                                                 crack_length='infinite' if request.shape == '360' else 'finite', surface=request.surface,
                                                 inside_radius=request.inside_radius, thickness=request.thickness, depth=request.depth,
                                                 half_length=request.half_length, unit='mm' if request.unit_system == 'SI' else 'in'))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('circumferential', result)

    @app.post('/api/longitudinal-crack')
    def longitudinal_crack(request: LongitudinalRequest):
        from .ffs.longitudinal import longitudinal
        try:
            result = longitudinal(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        names = {'deepest': ('Deepest', 'square', '#3b78b5'), 'surface': ('Surface', 'triangle', '#9bc23c')}
        result['fad_svg'] = fad_chart([{'label': names[p['position']][0], 'marker': names[p['position']][1], 'color': names[p['position']][2],
                                        'points': [(result['lr'], p['fad']['kr'], None)]} for p in result['points']],
                                      lr_max=result['lr_max'], title='Longitudinal crack FAD')
        figure = figure_payload(figure_selection(method=result['solution'].split(' ')[0], orientation='longitudinal', surface=request.surface,
                                                 inside_radius=request.inside_radius, thickness=request.thickness, depth=request.depth,
                                                 half_length=request.half_length, unit='mm' if request.unit_system == 'SI' else 'in'))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('longitudinal', result)

    @app.post('/api/sphere-crack')
    def sphere_crack(request: SphereRequest):
        from .ffs.sphere import sphere
        try:
            result = sphere(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        names = {'deepest': ('Deepest', 'square', '#3b78b5'), 'surface': ('Surface point', 'triangle', '#9bc23c'),
                 'inside_surface': ('Inside surface', 'square', '#3b78b5'), 'outside_surface': ('Outside surface', 'triangle', '#9bc23c')}
        result['fad_svg'] = fad_chart([{'label': names[p['position']][0], 'marker': names[p['position']][1], 'color': names[p['position']][2],
                                        'points': [(result['lr'], p['fad']['kr'], None)]} for p in result['points']],
                                      lr_max=result['lr_max'], title='Sphere crack FAD')
        figure = figure_payload(figure_selection(method=result['solution'].split(' ')[0], component='sphere',
                                                 crack_type='through_wall' if request.shape == 'through_wall' else 'surface',
                                                 crack_length='infinite' if request.shape == '360' else 'finite', surface=request.surface,
                                                 inside_radius=request.inside_radius, thickness=request.thickness,
                                                 depth=None if request.shape == 'through_wall' else request.depth,
                                                 half_length=None if request.shape == '360' else request.half_length,
                                                 unit='mm' if request.unit_system == 'SI' else 'in'))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('sphere', result)

    @app.post('/api/plate-crack')
    def plate_crack(request: PlateRequest):
        from .ffs.plate import plate
        try:
            result = plate(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        names = {'deepest': ('Deepest', 'square', '#3b78b5'), 'surface': ('Surface point', 'triangle', '#9bc23c'), 'tip': ('Crack tip', 'square', '#3b78b5')}
        result['fad_svg'] = fad_chart([{'label': names[p['position']][0], 'marker': names[p['position']][1], 'color': names[p['position']][2],
                                        'points': [(result['lr'], p['fad']['kr'], None)]} for p in result['points']],
                                      lr_max=result['lr_max'], title='Plate crack FAD')
        figure = figure_payload(figure_selection(method=result['solution'].split(' ')[0], component='plate',
                                                 crack_type='through_wall' if request.shape == 'through_wall' else 'surface',
                                                 crack_length='infinite' if request.shape == 'infinite' else 'finite', surface='outside',
                                                 inside_radius=request.half_width, thickness=request.thickness,
                                                 depth=None if request.shape == 'through_wall' else request.depth,
                                                 half_length=None if request.shape == 'infinite' else request.half_length,
                                                 unit='mm' if request.unit_system == 'SI' else 'in'))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('plate', result)

    @app.post('/api/embedded-crack')
    def embedded_crack(request: EmbeddedRequest):
        from .ffs.embedded import embedded
        try:
            result = embedded(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        names = {'A': ('Point A', 'square', '#3b78b5'), 'B': ('Point B', 'triangle', '#9bc23c'), 'C': ('Point C (end)', 'cross', '#c46a3a')}
        result['fad_svg'] = fad_chart([{'label': names[p['position']][0], 'marker': names[p['position']][1], 'color': names[p['position']][2],
                                        'points': [(result['lr'], p['fad']['kr'], None)]} for p in result['points']],
                                      lr_max=result['lr_max'], title='Embedded crack FAD')
        figure = figure_payload(figure_selection(method=result['solution'].split(' ')[0], component='embedded', orientation=request.orientation,
                                                 crack_length='infinite' if request.shape == 'infinite' else 'finite',
                                                 inside_radius=request.d1, thickness=request.thickness, depth=request.depth,
                                                 half_length=request.half_length, unit='mm' if request.unit_system == 'SI' else 'in',
                                                 reversed_field=result.get('reversed_field', False),
                                                 stress=({'membrane': request.membrane_stress, 'bending': request.bending_stress}
                                                         if request.loading == 'membrane_bending' else None)))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('embedded', result)

    @app.post('/api/nozzle-crack')
    def nozzle_crack(request: NozzleRequest):
        from .ffs.nozzle import nozzle
        try:
            result = nozzle(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        names = {'bisector': ('Bisector (φ = π/4)', 'square', '#3b78b5'), 'surface': ('Wall surfaces (φ = 0, π/2)', 'triangle', '#9bc23c')}
        result['fad_svg'] = fad_chart([{'label': names[p['position']][0], 'marker': names[p['position']][1], 'color': names[p['position']][2],
                                        'points': [(result['lr'], p['fad']['kr'], None)]} for p in result['points']],
                                      lr_max=result['lr_max'], title='Nozzle corner crack FAD')
        figure = figure_payload(figure_selection(method=result['solution'].split(' ')[0], component='nozzle', inside_radius=request.nozzle_diameter,
                                                 thickness=request.thickness, depth=request.depth, nozzle_thickness=request.nozzle_thickness,
                                                 unit='mm' if request.unit_system == 'SI' else 'in'))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('nozzle', result)

    @app.post('/api/bar-crack')
    def bar_crack(request: BarRequest):
        from .ffs.bar import bar
        try:
            result = bar(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        result['fad_svg'] = fad_chart([{'label': 'Deepest point', 'marker': 'square', 'color': BASE_COLOR,
                                        'points': [(result['lr'], result['points'][0]['fad']['kr'], None)]}], lr_max=result['lr_max'], title='Bar or bolt crack FAD')
        figure = figure_payload(figure_selection(method=result['solution'].split(' ')[0], component='bar', inside_radius=request.radius, depth=request.depth,
                                                 unit='mm' if request.unit_system == 'SI' else 'in'))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('bar', result)

    @app.post('/api/ring-crack')
    def ring_crack(request: RingRequest):
        from .ffs.ring import ring
        try:
            result = ring(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        result['fad_svg'] = fad_chart([{'label': 'Crack front', 'marker': 'square', 'color': BASE_COLOR,
                                        'points': [(result['lr'], result['points'][0]['fad']['kr'], None)]}], lr_max=result['lr_max'], title='Ring-stiffened cylinder crack FAD')
        figure = figure_payload(figure_selection(method=result['solution'].split(' ')[0], component='ring', inside_radius=request.inside_radius,
                                                 surface='outside' if request.configuration == 'external_vacuum' else 'inside',
                                                 thickness=request.thickness, depth=request.depth, unit='mm' if request.unit_system == 'SI' else 'in'))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('ring', result)

    @app.post('/api/fillet-crack')
    def fillet_crack(request: FilletRequest):
        from .ffs.fillet import fillet
        try:
            result = fillet(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        names = {'deepest': ('Deepest point (source B)', 'square', '#3b78b5'), 'surface': ('Surface point (source A)', 'triangle', '#9bc23c')}
        result['fad_svg'] = fad_chart([{'label': names[p['position']][0], 'marker': names[p['position']][1], 'color': names[p['position']][2],
                                        'points': [(result['lr'], p['fad']['kr'], None)]} for p in result['points']],
                                      lr_max=result['lr_max'], title='Fillet-weld crack FAD')
        figure = figure_payload(figure_selection(method='KFWSCE1', component='fillet', inside_radius=request.half_width, thickness=request.thickness,
                                                 depth=request.depth, half_length=request.half_length, nozzle_thickness=request.weld_toe_radius,
                                                 unit='mm' if request.unit_system == 'SI' else 'in'))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('fillet', result)

    @app.post('/api/weight-function')
    def weight_function_crack(request: WeightFunctionRequest):
        from .ffs.weight_function import weight_function, FAMILIES
        try:
            result = weight_function(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        names = {'deepest': ('Deepest point', 'square', '#3b78b5'), 'surface': ('Surface point', 'triangle', '#9bc23c')}
        result['fad_svg'] = fad_chart([{'label': names[p['position']][0], 'marker': names[p['position']][1], 'color': names[p['position']][2],
                                        'points': [(result['lr'], p['fad']['kr'], None)]} for p in result['points']],
                                      lr_max=result['lr_max'], title='Weight-function FAD')
        paired = {'plate_infinite': dict(method='KPSCL1', component='plate', crack_length='infinite'),
                  'plate_semi': dict(method='KPSCE2', component='plate'),
                  'cyl_long_infinite': dict(method='KCSCLE2', crack_length='infinite'),
                  'cyl_long_semi': dict(method='KCSCLE2'),
                  'cyl_circ_360': dict(method='KCSCCL2', orientation='circumferential', crack_length='infinite'),
                  'cyl_circ_semi': dict(method='KCSCCE2', orientation='circumferential'),
                  'sphere_360': dict(method='KSSCCL2', component='sphere', crack_length='infinite'),
                  'sphere_semi': dict(method='KSSCCE2', component='sphere')}[request.family]
        sel = figure_selection(surface=request.surface, inside_radius=request.inside_radius if request.family != 'plate_semi' else request.half_width,
                               thickness=request.thickness, depth=request.depth, half_length=request.half_length,
                               unit='mm' if request.unit_system == 'SI' else 'in', **paired)
        method, rmethod, clause = FAMILIES[request.family]
        kc, rc = clause.split(' / ')
        sel.update(solution=method, solution_clause=kc, reference_solution=rmethod, reference_clause=rc,
                   loading='through-wall arbitrary stress distribution (9B.14 weight function)')
        figure = figure_payload(sel)
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('weight_function', result)

    @app.post('/api/hole-crack')
    def hole_crack(request: HoleRequest):
        from .ffs.hole import hole
        try:
            result = hole(request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        names = {'tip': ('Crack tip', 'square', '#3b78b5'), 'deepest': ('Deepest point', 'square', '#3b78b5'),
                 'surface': ('Surface point', 'triangle', '#9bc23c')}
        result['fad_svg'] = fad_chart([{'label': names[p['position']][0], 'marker': names[p['position']][1], 'color': names[p['position']][2],
                                        'points': [(result['lr'], p['fad']['kr'], None)]} for p in result['points']],
                                      lr_max=result['lr_max'], title='Plate-with-hole crack FAD')
        figure = figure_payload(figure_selection(method=result['solution'].split(' ')[0], component='hole', inside_radius=request.hole_radius,
                                                 thickness=request.thickness, depth=request.depth, half_length=request.half_length,
                                                 unit='mm' if request.unit_system == 'SI' else 'in'))
        result['figure'] = {k: figure[k] for k in ('svg', 'caption', 'figure_figure', 'figure_pdf_page', 'solution', 'reference_solution')}
        return with_fingerprint('hole', result)

    @app.post('/api/level1')
    def level1_screening(request: Level1Request):
        from .ffs.level1 import level1
        try:
            return with_fingerprint('level1', level1(request))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc


    # ---- Immutable tool-run records (P1-4, owner decision 2026-10-17; schema 5, tool_runs.py) ----
    # The registry reuses the endpoint functions above verbatim: a save revalidates the exact request
    # through the same pydantic model, recalculates through the same code path, and refuses a stale
    # preview fingerprint. Reopening never recalculates.
    tool_registry = {
        'coa': {'model': CrackOpeningAreaRequest, 'endpoint': coa, 'name': 'Crack opening area · Annex 9E', 'versions': ['coa_calculator']},
        'infinite': {'model': InfiniteCrackRequest, 'endpoint': infinite, 'name': 'Infinite crack · KCSCLL1/2', 'versions': ['infinite_crack_calculator']},
        'growth': {'model': CrackGrowthRequest, 'endpoint': growth, 'name': 'Fatigue growth · 9F.5', 'versions': ['crack_growth_calculator', 'rainflow_counter']},
        'through_wall': {'model': ThroughWallRequest, 'endpoint': through_wall_crack, 'name': 'Through-wall cracks · KCTCL/KCTCC', 'versions': ['through_wall_calculator']},
        'lbb': {'model': LbbRequest, 'endpoint': leak_before_break, 'name': 'Leak-before-break · 9.5.2', 'versions': ['lbb_calculator', 'through_wall_calculator', 'coa_calculator']},
        'circumferential': {'model': CircumferentialRequest, 'endpoint': circumferential_crack, 'name': 'Circumferential crack · KCSCCL/KCSCCE', 'versions': ['circumferential_crack_calculator']},
        'longitudinal': {'model': LongitudinalRequest, 'endpoint': longitudinal_crack, 'name': 'Longitudinal crack · KCSCLE1/KCSCLE2', 'versions': ['longitudinal_crack_calculator']},
        'sphere': {'model': SphereRequest, 'endpoint': sphere_crack, 'name': 'Sphere crack · KSTC/KSSCC', 'versions': ['sphere_crack_calculator']},
        'plate': {'model': PlateRequest, 'endpoint': plate_crack, 'name': 'Plate crack · KPTC/KPSCL/KPSCE', 'versions': ['plate_crack_calculator']},
        'embedded': {'model': EmbeddedRequest, 'endpoint': embedded_crack, 'name': 'Embedded crack · KPECL/KPECE', 'versions': ['embedded_crack_calculator']},
        'nozzle': {'model': NozzleRequest, 'endpoint': nozzle_crack, 'name': 'Nozzle corner crack · KNCC', 'versions': ['nozzle_crack_calculator']},
        'bar': {'model': BarRequest, 'endpoint': bar_crack, 'name': 'Bar / bolt crack · KBSC', 'versions': ['bar_crack_calculator']},
        'ring': {'model': RingRequest, 'endpoint': ring_crack, 'name': 'Ring-stiffened crack · KRCSCCL', 'versions': ['ring_crack_calculator']},
        'fillet': {'model': FilletRequest, 'endpoint': fillet_crack, 'name': 'Fillet weld crack · KFWSCE1', 'versions': ['fillet_crack_calculator']},
        'weight_function': {'model': WeightFunctionRequest, 'endpoint': weight_function_crack, 'name': 'Arbitrary stress · 9B.14', 'versions': ['weight_function_calculator']},
        'hole': {'model': HoleRequest, 'endpoint': hole_crack, 'name': 'Plate with hole · KPHTC/KPHSC', 'versions': ['hole_crack_calculator']},
        'level1': {'model': Level1Request, 'endpoint': level1_screening, 'name': 'Level 1 screening · 9.4.2', 'versions': ['level1_screening']},
        'stress_analysis': {'model': StressAnalysisRequest, 'endpoint': stress_analysis_tool, 'name': 'Stress analysis · 9B.2/9C.2', 'versions': ['stress_analysis_calculator']},
        'charpy': {'model': CharpyToughnessRequest, 'endpoint': charpy_toughness_tool, 'name': 'Charpy & toughness · 9F.2/9F.3', 'versions': ['charpy_toughness_calculator']},
        'estimation': {'model': ToughnessEstimationRequest, 'endpoint': toughness_estimation_tool, 'name': 'Toughness estimation · 9F.4', 'versions': ['toughness_estimation_calculator']},
        'laws': {'model': GrowthLawsRequest, 'endpoint': growth_laws_tool, 'name': 'Crack growth laws · 9F.5', 'versions': ['growth_laws_calculator']},
    }

    @app.post('/api/tool-runs', status_code=201, responses={200: {'description': 'Identical save retry'}})
    def archive_tool_run(request: SaveToolRunRequest, response: Response, http: Request):
        project_guard(http, request.project_id, 'write')
        try:
            record, created = save_tool_run(store, tool_registry, request, app_version=APP_VERSION, versions=development_versions(),
                                            audit=save_audit(http, 'tool_run_saved', tool=request.tool, title=request.title))
        except ValueError as exc:  # unknown tool or a request the tool's own model refuses
            raise HTTPException(422, str(exc)) from exc
        response.status_code = 201 if created else 200
        return record

    @app.get('/api/tool-runs')
    def saved_tool_runs(http: Request, project_id: str | None = Query(default=None, min_length=1, max_length=100),
                        limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0)):
        project_guard(http, project_id, 'read')
        return store.tool_runs(project_id, limit, offset, hidden=hidden_for(http))

    @app.get('/api/tool-runs/{run_id}')
    def saved_tool_run(run_id: str, http: Request):
        # The stored record verbatim: no recalculation on reopen (P1-4).
        record_guard(http, 'tool_run', run_id, 'read')
        return store.tool_run(run_id)

    @app.get('/api/tool-runs/{run_id}/report', response_class=HTMLResponse)
    def saved_tool_run_report(run_id: str, http: Request, issuance: str | None = None):
        record_guard(http, 'tool_run', run_id, 'read')
        report_policy('tool_run', run_id, store.current_review('tool_run', run_id))
        iss, rendition = issuance_for('tool_run', run_id, issuance)
        return HTMLResponse(tool_run_report(store.tool_run(run_id), review=store.current_review('tool_run', run_id), comments=store.comments('tool_run', run_id),
                                            saved_by=store.saved_by('tool_run', run_id), issuance=iss, rendition=rendition), headers=REPORT_HEADERS)

    @app.post('/api/primary-profile')
    def primary_profile(request: PrimaryProfileRequest):
        from .ffs import primary_profile as builder
        try:
            if request.method == 'lame':
                if request.pressure is None or request.inside_radius is None or request.thickness is None:
                    raise ValueError('The Lamé profile needs the pressure, inside radius and thickness.')
                return builder.from_lame(request.pressure, request.inside_radius, request.thickness)
            if request.method == 'membrane_bending':                                                     # 0.99.74 (EDR-H99)
                if request.membrane_stress is None or request.bending_stress is None:
                    raise ValueError('The membrane-and-bending profile needs σm and σb.')
                return builder.from_membrane_bending(request.membrane_stress, request.bending_stress)
            if not request.points:
                raise ValueError('Paste the through-wall stress points (x, σ), one per line.')
            return builder.from_points([tuple(p) for p in request.points], request.thickness, request.x_basis)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post('/api/flaw-figure')
    def flaw_figure(request: FlawFigureRequest):
        return figure_payload(figure_selection(**request.model_dump()))

    @app.post('/api/compare')
    def compare(request: CompareRequest, http: Request):
        for assessment_id in request.assessment_ids:
            record_guard(http, 'assessment', assessment_id, 'read')
        if len(set(request.assessment_ids)) != len(request.assessment_ids):
            raise HTTPException(422, 'Choose distinct saved runs to compare.')
        try:
            return compare_runs([load(assessment_id) for assessment_id in request.assessment_ids])
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get('/api/workspace')
    def workspace():
        return {'name': os.environ.get('FFS_WORKSPACE_NAME', 'Local workspace'), 'demo': os.environ.get('FFS_WORKSPACE_DEMO') == '1',
                'database': store.label, 'database_kind': store.dialect, 'application_version': APP_VERSION, 'accounts': store.has_users(),
                'policy': {'name': current_policy()['policy']['name'], 'sequence': current_policy()['sequence']}}

    @app.get('/api/development')
    def development():
        catalog_data = catalog()
        return development_summary(development_versions(), catalog_data.get('coverage'))

    @app.get('/api/projects')
    def projects(http: Request, include_archived: bool = False):
        # Administrators see every project (they manage membership); everyone else does not see restricted projects they are not in.
        hidden = set() if is_administrator(actor_of(http)) else hidden_for(http)
        return [project_view(http, p) for p in store.projects(include_archived, hidden=hidden)]

    @app.post('/api/projects', status_code=201)
    def create_project(request: ProjectCreate, http: Request):
        # 0.99.32: a signed-in creator becomes the project's first lead.
        project = store.create_project(request.model_dump(), lead=actor_of(http))
        audit(http, 'project_created', 'project', project['id'], name=project['name'])
        return project_view(http, project)

    @app.patch('/api/projects/{project_id}')
    def update_project(project_id: str, request: ProjectUpdate, http: Request):
        project_guard(http, project_id, 'edit')
        project = store.update_project(project_id, request.model_dump())
        audit(http, 'project_updated', 'project', project_id, name=project['name'])
        return project

    @app.post('/api/projects/{project_id}/archive')
    def archive_project(project_id: str, http: Request):
        project_guard(http, project_id, 'edit')
        project = store.archive_project(project_id, True)
        audit(http, 'project_archived', 'project', project_id)
        return project

    @app.post('/api/projects/{project_id}/restore')
    def restore_project(project_id: str, http: Request):
        project_guard(http, project_id, 'edit')
        project = store.archive_project(project_id, False)
        audit(http, 'project_restored', 'project', project_id)
        return project

    @app.delete('/api/projects/{project_id}')
    def delete_project(project_id: str, http: Request):
        # Permanent delete only for an empty project; otherwise 409 and the records are kept.
        project_guard(http, project_id, 'edit')
        result = store.delete_project(project_id)
        audit(http, 'project_deleted', 'project', project_id)
        return result

    @app.get('/api/projects/{project_id}/report', response_class=HTMLResponse)
    def project_report(project_id: str, http: Request):
        project_guard(http, project_id, 'read')
        project = store.project(project_id)
        summaries = store.studies(project_id, 100, 0)['items']
        studies = [store.study(item['id']) for item in reversed(summaries)]
        try:
            runs = store.project_runs(project_id)
            for r in runs:
                report_policy('assessment', r['id'], store.current_review('assessment', r['id']))
            # 0.99.32: Project Access is printed once the project has a membership or visibility history (an open workspace has none).
            access = store.project_membership(project_id)
            html = render_project_report(project, runs, studies, versions=development_versions(), reviews={r['id']: store.current_review('assessment', r['id']) for r in runs},
                                         comments={r['id']: store.comments('assessment', r['id']) for r in runs}, issuances=store.issuance_counts('assessment', [r['id'] for r in runs]),
                                         access=access if access['history'] else None)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return HTMLResponse(html, headers=REPORT_HEADERS)

    @app.get('/api/projects/{project_id}/events')
    def project_events(project_id: str, http: Request):
        project_guard(http, project_id, 'read')
        store.project(project_id)
        return store.project_events(project_id)

    @app.get('/api/projects/{project_id}/members')
    def project_members(project_id: str, http: Request):
        # Members read the membership; an administrator who is not a member reads it to manage the project.
        project_guard(http, project_id, 'read', alternative='manage')
        return {**store.project_membership(project_id), 'roles': [{'code': c, 'title': t} for c, t in PROJECT_ROLE_TITLES.items()],
                'visibilities': list(VISIBILITIES), 'may': project_view(http, store.project(project_id))['may'], 'membership_version': MEMBERSHIP_VERSION}

    @app.post('/api/projects/{project_id}/members')
    def set_project_member(project_id: str, request: ProjectMemberSet, http: Request):
        project_guard(http, project_id, 'manage')
        store.project(project_id)
        user = store.user(user_id=request.user_id)
        if user is None:
            raise HTTPException(404, 'Account not found.')
        if user.get('disabled_at'):
            raise HTTPException(422, 'A disabled account cannot be made a project member.')
        try:
            store.set_project_member(project_id, request.user_id, request.project_role, actor_of(http), request.reason,
                                     audit=save_audit(http, 'project_member_set', user_id=request.user_id, username=user['username'], project_role=request.project_role))
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return project_members(project_id, http)

    @app.delete('/api/projects/{project_id}/members/{user_id}')
    def remove_project_member(project_id: str, user_id: str, http: Request):
        project_guard(http, project_id, 'manage')
        store.project(project_id)
        try:
            store.set_project_member(project_id, user_id, None, actor_of(http), audit=save_audit(http, 'project_member_removed', user_id=user_id))
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        if store.project_access(project_id)['visibility'] == 'restricted' and not can_see(actor_of(http), store.project_access(project_id), is_administrator(actor_of(http))):
            return {'project_id': project_id, 'removed': user_id, 'visible': False}   # a lead who removed themselves no longer sees the project
        return project_members(project_id, http)

    @app.put('/api/projects/{project_id}/visibility')
    def set_project_visibility(project_id: str, request: ProjectVisibilitySet, http: Request):
        project_guard(http, project_id, 'manage')
        store.project(project_id)
        try:
            store.set_project_visibility(project_id, request.visibility, actor_of(http), request.reason,
                                         audit=save_audit(http, 'project_visibility_set', visibility=request.visibility))
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return project_members(project_id, http)

    @app.get('/api/drafts')
    def drafts(http: Request, project_id: str | None = None):
        project_guard(http, project_id, 'read')
        return store.drafts(project_id, hidden=hidden_for(http))

    @app.post('/api/drafts', status_code=201)
    def create_draft(request: DraftCreate, http: Request):
        project_guard(http, request.project_id, 'write')
        draft = store.create_draft(request.project_id, request.model_dump(exclude={'project_id'}))
        audit(http, 'draft_created', 'draft', draft['id'], project_id=request.project_id, title=draft.get('title'))
        return draft

    @app.get('/api/drafts/{draft_id}')
    def draft(draft_id: str, http: Request):
        record_guard(http, 'draft', draft_id, 'read')
        return store.draft(draft_id)

    @app.put('/api/drafts/{draft_id}')
    def update_draft(draft_id: str, request: DraftUpdate, http: Request):
        record_guard(http, 'draft', draft_id, 'write', missing='Assessment draft not found.')
        draft = store.update_draft(draft_id, request.expected_revision, request.model_dump(exclude={'expected_revision'}))
        audit(http, 'draft_updated', 'draft', draft_id, revision=draft.get('revision'))
        return draft

    @app.get('/api/drafts/{draft_id}/revisions')
    def revisions(draft_id: str, http: Request):
        record_guard(http, 'draft', draft_id, 'read')
        return store.revisions(draft_id)

    @app.get('/api/drafts/{draft_id}/revisions/{revision}')
    def revision(draft_id: str, revision: int, http: Request):
        record_guard(http, 'draft', draft_id, 'read')
        return store.draft(draft_id, revision)

    @app.post('/api/drafts/{draft_id}/runs', status_code=201)
    def run_draft(draft_id: str, request: RunDraft, http: Request):
        record_guard(http, 'draft', draft_id, 'write')
        saved_draft = store.draft(draft_id)
        if saved_draft['revision'] != request.expected_revision:
            raise RevisionConflict('This draft changed in another session. Reload it before running.')
        refuse_if_policy_blocks(saved_draft['calculation'], saved_draft.get('basis') or {}, http)
        result = run(CalculationRequest.model_validate(saved_draft['calculation']))
        return store.save_draft_run(draft_id, request.expected_revision, result,
                                    audit=save_audit(http, 'run_saved', draft_id=draft_id, revision=request.expected_revision))

    @app.post('/api/input-relevance')
    def input_relevance_endpoint(request: dict):
        """0.93.0: which Assessment inputs the selected route uses; accepts the request as entered (may be incomplete)."""
        from .ffs.relevance import input_relevance
        from types import SimpleNamespace
        from .ffs.properties import annex_9d_choices
        # 0.99.38 (UI-014, EDR-H78): the Annex 9D choices the server guard accepts for this route, for the residual-profile form
        ns = lambda v: SimpleNamespace(**v) if isinstance(v, dict) else v
        route = SimpleNamespace(**{g: ns(request.get(g)) for g in ('bar', 'fillet', 'ring', 'nozzle', 'plate', 'sphere', 'embedded', 'circumferential',
                                                                    'hole', 'arbitrary', 'tee_junction')},    # 0.99.41 (R-59): every route block
                                crack_type=request.get('crack_type'))                                          # 0.99.43: through-wall routes
        try:
            choices = annex_9d_choices(route)
        except (AttributeError, KeyError, TypeError):
            choices = None
        relevance = input_relevance(request)
        # 0.99.42 (R-57, EDR-H83): the component-check capability the engine applies, for the form
        from .ffs.component_engine import component_check_capability
        return {**relevance, 'annex_9d_choices': choices, 'component_check': component_check_capability(route, relevance['fields'])}

    @app.get('/api/journey')
    def journey():
        """0.94.0: the guided steps and the sample projects (every demo record, to recreate from a blank start)."""
        from .ffs.journey import STEPS, samples
        return {'steps': STEPS, 'samples': samples()}

    @app.post('/api/request-check')
    def request_check_endpoint(request: dict):
        """0.94.0 (W3): what the request still needs before it can run, by the same validation the calculation applies."""
        from .ffs.request_check import request_check
        return request_check(request)

    # ---- Charpy sub-size conversion (0.92.0, 9F.2.2(b))
    from pydantic import BaseModel as _BM, ConfigDict as _CD, Field as _F

    class CharpySubsizeRequest(_BM):
        model_config = _CD(extra='forbid')
        unit_system: Literal['US', 'SI']
        cv_ss: float = _F(gt=0, allow_inf_nan=False)
        tt_ss: float = _F(allow_inf_nan=False)
        t_ss: float = _F(gt=0, allow_inf_nan=False)

    @app.post('/api/charpy-subsize')
    def charpy_subsize(body: CharpySubsizeRequest):
        from .ffs.toughness_9f import subsize_charpy
        try:
            return subsize_charpy(body.cv_ss, body.tt_ss, body.t_ss, body.unit_system == 'SI')
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    # ---- server-side PDF and record re-run (0.91.0)
    from datetime import datetime as _dt, timezone as _tz
    from pydantic import ValidationError as _ValidationError

    def pdf_of(html_response, filename):
        try:
            data = html_to_pdf(html_response.body.decode('utf-8'))
        except PdfUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc
        return Response(content=data, media_type='application/pdf',
                        headers={'Content-Disposition': f'inline; filename="{filename}"', 'X-Content-Type-Options': 'nosniff'})

    def safe_name(text_value):
        return ''.join(ch if ch.isalnum() or ch in '-_. ' else '_' for ch in (text_value or 'report'))[:80].strip() or 'report'

    @app.get('/api/pdf/status')
    def pdf_status():
        browser = find_browser()
        return {'available': browser is not None, 'renderer': 'headless Chromium print-to-PDF' if browser else None, 'pdf_version': PDF_VERSION}

    @app.get('/api/assessments/{assessment_id}/engineering-report.pdf')
    def engineering_report_pdf(assessment_id: str, http: Request):
        return pdf_of(engineering_report(assessment_id, http), safe_name(load(assessment_id)['name']) + ' - engineering report.pdf')

    @app.get('/api/assessments/{assessment_id}/report.pdf')
    def report_pdf(assessment_id: str, http: Request):
        return pdf_of(report(assessment_id, http), safe_name(load(assessment_id)['name']) + ' - calculation record.pdf')

    @app.get('/api/tool-runs/{run_id}/report.pdf')
    def tool_run_report_pdf(run_id: str, http: Request):
        return pdf_of(saved_tool_run_report(run_id, http), safe_name(store.tool_run(run_id).get('title')) + '.pdf')

    @app.get('/api/studies/{study_id}/report.pdf')
    def study_report_pdf(study_id: str, http: Request):
        return pdf_of(saved_study_report(study_id, http), safe_name(store.study(study_id)['preview']['name']) + ' - study.pdf')

    @app.get('/api/projects/{project_id}/report.pdf')
    def project_report_pdf(project_id: str, http: Request):
        return pdf_of(project_report(project_id, http), safe_name(store.project(project_id)['name']) + ' - engineering report.pdf')

    def rerun_record(record_type, record_id, http):
        if record_type not in RECORD_TYPES or not store.record_exists(record_type, record_id):
            raise HTTPException(404, 'Record not found.')
        record_guard(http, record_type, record_id, 'read', missing='Record not found.')
        out = {'record_type': record_type, 'record_id': record_id, 'rerun_at': _dt.now(_tz.utc).isoformat(), 'rerun_version': RERUN_VERSION,
               'current_versions': f'application {APP_VERSION}, engine {ENGINE_VERSION}', 'overwritten': False}
        try:
            if record_type == 'assessment':
                rec = store.get(record_id); stored = rec['result']; out['name'] = rec['name']
                out['stored_versions'] = f'engine {stored.get("engine_version")}'
                current = calculate(CalculationRequest.model_validate(rec['request']))
            elif record_type == 'tool_run':
                rec = store.tool_run(record_id); stored = rec['result']; out['name'] = rec.get('title') or rec['tool']
                out['stored_versions'] = f'application {rec.get("app_version")}, ' + ', '.join(f'{k} {v}' for k, v in (rec.get('calculator_versions') or {}).items())
                entry = tool_registry[rec['tool']]
                current = entry['endpoint'](entry['model'].model_validate(rec['request']))
            else:
                rec = store.study(record_id); stored = rec['preview']; out['name'] = stored['name']
                out['stored_versions'] = f'engine {stored.get("engine_version")}, study {stored.get("study_version")}'
                current = preview_study(StudyRequest.model_validate(stored['request']))
        except (ValueError, _ValidationError, HTTPException, OverflowError) as exc:
            detail = exc.detail if isinstance(exc, HTTPException) else str(exc)
            out.update(rerunnable=False, refusal=f'The stored request is not accepted by the current engine: {str(detail)[:600]}')
            out.setdefault('name', record_id); out.setdefault('stored_versions', '')
            return out
        out.update(rerunnable=True, refusal=None, summary=rerun_summary(record_type, stored, current), difference=rerun_compare(stored, current))
        return out

    @app.get('/api/rerun/{record_type}/{record_id}')
    def rerun(record_type: str, record_id: str, http: Request):
        return rerun_record(record_type, record_id, http)

    @app.get('/api/rerun/{record_type}/{record_id}/report', response_class=HTMLResponse)
    def rerun_report(record_type: str, record_id: str, http: Request):
        return HTMLResponse(rerun_html(rerun_record(record_type, record_id, http)), headers=REPORT_HEADERS)

    @app.get('/api/rerun/{record_type}/{record_id}/report.pdf')
    def rerun_report_pdf(record_type: str, record_id: str, http: Request):
        rec = rerun_record(record_type, record_id, http)
        return pdf_of(HTMLResponse(rerun_html(rec)), safe_name(rec['name']) + ' - re-run.pdf')

    app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
    return app


app = create_app()

