# Minimal django-allauth settings.
# NOTE: Provider app credentials (client id/secret) must be configured
# via environment variables or the django admin/site.

# Newer allauth versions deprecate ACCOUNT_*_REQUIRED and ACCOUNT_AUTHENTICATION_METHOD.
# Use ACCOUNT_SIGNUP_FIELDS / ACCOUNT_LOGIN_METHODS instead.
ACCOUNT_SIGNUP_FIELDS = [
    'email*',
    'username*',
    'password1*',
    'password2*',
]

ACCOUNT_LOGIN_METHODS = {'username'}

ACCOUNT_EMAIL_VERIFICATION = "none"

SOCIALACCOUNT_LOGIN_ON_GET = True

LOGIN_REDIRECT_URL = "/home/dashboard"
ACCOUNT_LOGOUT_REDIRECT_URL = "/home/login"

# Ensure allauth renders templates from the normal template dirs.
SITE_ID = 1



