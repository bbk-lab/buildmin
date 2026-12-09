"""Login with Supabase. Each browser session gets its own client, so users never share a login."""
import streamlit as st


def _cfg():
    try:
        return st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"]
    except Exception:
        return None


def enabled():
    return _cfg() is not None


def client():
    ss = st.session_state
    if "sb" not in ss:
        from supabase import create_client
        url, key = _cfg()
        ss["sb"] = create_client(url, key)
    return ss["sb"]


def _who(res):
    u = getattr(res, "user", None)
    return {"id": u.id, "email": u.email} if u else None


def require_login():
    """Call at the top of every page. Shows the login screen until the user is signed in."""
    from core.brand import APP_CSS, LOGO_SVG

    st.markdown(APP_CSS, unsafe_allow_html=True)
    ss = st.session_state
    if not enabled():
        st.sidebar.info("Guest mode: login is not set up, so saving is switched off.")
        return None
    if ss.get("user"):
        from core.store import project_bar
        with st.sidebar:
            st.caption(f"Signed in as {ss['user']['email']}")
            if st.button("Sign out", key="signout"):
                try:
                    client().auth.sign_out()
                finally:
                    for k in ("sb", "user", "project_id"):
                        ss.pop(k, None)
                st.rerun()
            st.divider()
            project_bar()
        return ss["user"]

    st.markdown(
        f'<div style="display:flex;justify-content:center;margin:8px 0 10px">{LOGO_SVG}</div>',
        unsafe_allow_html=True,
    )
    st.title("BuildMinAI")
    st.caption("Sign in to open your tools and saved projects.")
    t_in, t_up, t_reset = st.tabs(["Sign in", "Create account", "Forgot password"])
    with t_in:
        with st.form("login"):
            e = st.text_input("Email", key="login_email")
            p = st.text_input("Password", type="password", key="login_pw")
            if st.form_submit_button("Sign in"):
                try:
                    ss["user"] = _who(client().auth.sign_in_with_password({"email": e.strip(), "password": p}))
                    st.rerun()
                except Exception as ex:
                    st.error(f"Sign in failed: {ex}")
    with t_up:
        with st.form("signup"):
            e = st.text_input("Email", key="signup_email")
            p = st.text_input("Choose a password (at least 8 characters)", type="password", key="signup_pw")
            if st.form_submit_button("Create account"):
                try:
                    res = client().auth.sign_up({"email": e.strip(), "password": p})
                    if getattr(res, "session", None):
                        ss["user"] = _who(res)
                        st.rerun()
                    st.success("Account created. Check your email to confirm it, then sign in.")
                except Exception as ex:
                    st.error(f"Could not create the account: {ex}")
    with t_reset:
        with st.form("reset"):
            e = st.text_input("Email", key="reset_email")
            if st.form_submit_button("Send reset link"):
                try:
                    client().auth.reset_password_for_email(e.strip())
                    st.success("If that email has an account, a reset link is on its way.")
                except Exception as ex:
                    st.error(f"Could not send the link: {ex}")
    st.stop()
