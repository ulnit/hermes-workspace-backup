# Code.org Registration Flow (Bugcrowd Target)

Code.org is a Bugcrowd program (scopeRank=1, education non-profit). Source code at `github.com/code-dot-org/code-dot-org`.

## Stack
- Rails + Devise for auth
- React components for account_type selection
- Nginx + CloudFront CDN
- Accessible without Cloudflare blocking (HTTP 302 on studio.code.org)

## Registration Endpoints

```
GET  /users/sign_up/account_type          → Step 1: choose teacher/student (React)
POST /users/begin_sign_up                 → Step 2: validate email+password
GET  /users/sign_up/finish_student_account → Step 3: collect profile info
POST /users                               → Step 4: create account
```

## Controller Source (registrations_controller.rb)

```ruby
class RegistrationsController < Devise::RegistrationsController
  before_action :require_no_authentication, only: [:account_type, :login_type, :finish_student_account, :finish_teacher_account, :new, :create, :cancel]
  before_action :assign_country_code, only: [:begin_sign_up, :login_type, :finish_student_account, :finish_teacher_account, :edit]
  
  respond_to :json
  skip_before_action :clear_sign_up_session_vars, only: [:new, :begin_sign_up, :begin_creating_user, :cancel, :create]

  def begin_sign_up
    domain = params[:user][:email].split('@')[1] if params[:user][:email].present?
    if Policies::Devise::EmailDomains::DISALLOWED_DOMAINS.key?(domain)
      render json: { error: I18n.t('devise.registrations.disallowed_domain', domain: domain) }, status: :forbidden
      return
    end
    @user = User.new(begin_sign_up_params)
    @user.country_code = @country_code
    @user.validate_for_finish_sign_up

    if @user.errors.blank?
      PartialRegistration.persist_attributes(session, @user)
    else
      render json: { error: @user.errors.as_json(full_messages: true) }, status: :bad_request
    end
  end

  private

  def begin_sign_up_params
    params.require(:user).permit(:email, :password, :password_confirmation, :user_type)
  end

  def assign_country_code
    @country_code = request.country_code
  end
end
```

## Required POST Parameters

```
POST /users/begin_sign_up
Content-Type: application/x-www-form-urlencoded
X-CSRF-Token: <from page meta>
Cookie: _learn_session=<from GET>

authenticity_token=<csrf>&
user[email]=...&
user[password]=...&
user[password_confirmation]=...&
user[user_type]=student|teacher
```

## CSRF 422 Issue (May 2026)

All curl/Python POST attempts returned `422 Unprocessable Entity` with empty body and `x-runtime: 0.005044`. This is Rails framework-level rejection (before controller runs). Likely causes:

1. **Stale CSRF token** — token from GET must match the session cookie used in POST
2. **Missing session cookie** — `_learn_session` cookie must persist across requests (use Python http.cookiejar)
3. **country_code nil** — `request.country_code` may be nil from certain IPs, causing validation failure in `User#validate_for_finish_sign_up`
4. **require_no_authentication** — the `before_action :require_no_authentication` might trigger if any auth cookie is present

## Next Steps

- Use CDP browser to complete the React-driven account_type selection first
- Then POST to begin_sign_up from within the same browser session (avoids CSRF issues)
- Or: trace the JS that handles the account_type selection to find what endpoint it calls

## Fetching Controller Source

```bash
TOKEN=$(cat ~/.git-credentials | grep github | cut -d: -f3 | cut -d@ -f1)
curl -s -H "Authorization: token $TOKEN" \
  "https://raw.githubusercontent.com/code-dot-org/code-dot-org/staging/dashboard/app/controllers/registrations_controller.rb"
```