"""Local QA entry point. The release image does not include this module."""

import os
from urllib.parse import urlsplit

from flask import abort, redirect, render_template_string, request, session, url_for
from flask_wtf.csrf import generate_csrf

from app.routes import login_override
from entrypoint.entrypoint_mainwrap import application


QA_ADDRESS = urlsplit(os.environ["QA_BASE_URL"])
LOCAL_HOSTS = {QA_ADDRESS.netloc, f"localhost:{QA_ADDRESS.port}"}
ACCOUNTS = {
    "admin": ("Administrator", os.environ["QA_ADMIN_EMAIL"], os.environ["QA_ADMIN_PASSWORD"]),
    "reader": ("Reader", os.environ["QA_USER_EMAIL"], os.environ["QA_USER_PASSWORD"]),
}
NAV_MARKER = "<!-- Static navbar -->"
ROLE_TOOLBAR = """
<form id="qa-role-switcher" class="container-fluid" method="post" action="{{ action }}">
  <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
  <strong>Local QA</strong>
  <span>({{ current_role }})</span>
  {% for key, label in roles %}
  <button class="btn btn-default btn-sm" name="role" value="{{ key }}">{{ label }}</button>
  {% endfor %}
</form>
"""


@application.post("/_qa/role")
def qa_switch_role():
    if request.host not in LOCAL_HOSTS:
        abort(404)

    role = request.form.get("role")
    if role == "guest":
        session.clear()
        login_override._logout_current_user()
    else:
        account = ACCOUNTS.get(role)
        if account is None:
            abort(400, "Unknown QA role.")
        label, email, password = account
        user = login_override._authenticate_credentials(email, password)
        if user is None:
            abort(403, f"The QA {label.lower()} account could not sign in. Rerun QA setup.")
        session.clear()
        login_override._logout_current_user()
        login_override._perform_login(user, False, email)
        login_override._reset_catalog_scope_to_all_if_no_next(None)

    return redirect("/", code=303)


@application.after_request
def add_role_toolbar(response):
    if (
        request.host not in LOCAL_HOSTS
        or request.method != "GET"
        or request.args.get("auth")
        or response.status_code != 200
        or response.mimetype != "text/html"
        or response.direct_passthrough
        or response.headers.get("Content-Encoding")
    ):
        return response

    html = response.get_data(as_text=True)
    if NAV_MARKER not in html:
        return response

    roles = [(key, account[0]) for key, account in ACCOUNTS.items()] + [("guest", "Guest")]
    current = login_override.cw_current_user
    current_role = "Guest"
    if current.is_authenticated:
        current_role = next(
            (label for label, email, _ in ACCOUNTS.values() if current.email == email),
            "Signed in",
        )
    toolbar = render_template_string(
        ROLE_TOOLBAR,
        action=url_for("qa_switch_role"),
        csrf_token=generate_csrf(),
        current_role=current_role,
        roles=roles,
    )
    response.set_data(html.replace(NAV_MARKER, toolbar + NAV_MARKER, 1))
    response.cache_control.no_store = True
    return response
