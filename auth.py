"""Strava authentication."""
import requests


TIMEOUT_SECONDS = 30


def _token_request(data):
    try:
        return requests.post(
            'https://www.strava.com/oauth/token', data=data, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as e:
        raise RuntimeError(f"Could not reach Strava: {e}")


def refresh_access_token(client_id, client_secret, refresh_token):
    """Refresh access token using refresh token."""
    response = _token_request({
        'client_id': client_id,
        'client_secret': client_secret,
        'grant_type': 'refresh_token',
        'refresh_token': refresh_token
    })

    if response.status_code in (400, 401):
        raise RuntimeError(
            f"Strava rejected the refresh token. Run authorize.py. Response: {response.text}")

    if response.status_code != 200:
        raise RuntimeError(
            f"Strava API token refresh failed with status {response.status_code}. "
            f"Response: {response.text}"
        )

    data = response.json()

    if 'access_token' not in data:
        raise RuntimeError(
            f"Strava API response missing 'access_token'. "
            f"Response keys: {list(data.keys())}"
        )

    return data


def exchange_code_for_tokens(client_id, client_secret, code):
    """Exchange authorization code for access and refresh tokens."""
    response = _token_request({
        'client_id': client_id,
        'client_secret': client_secret,
        'code': code,
        'grant_type': 'authorization_code'
    })

    if response.status_code != 200:
        raise RuntimeError(
            f"Strava OAuth token exchange failed with status {response.status_code}. "
            f"Response: {response.text}"
        )

    data = response.json()

    if 'access_token' not in data:
        raise RuntimeError(
            f"Strava OAuth response missing 'access_token'. "
            f"Response keys: {list(data.keys())}"
        )

    return data
