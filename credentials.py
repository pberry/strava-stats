"""The logins this project uses, kept in .env.

Values are read from the file only, never from the shell environment.
Errors are RuntimeError with a message saying what to do.
"""
import os
import re
import tempfile
import time

from dotenv import dotenv_values

from auth import refresh_access_token

# Refresh a token this long before it expires
REFRESH_BUFFER_SECONDS = 300


def strava_access_token(env_file='.env'):
    """Return a valid Strava access token, refreshing and saving if needed."""
    values = _read(env_file)
    client_id, client_secret = strava_app(env_file)
    refresh_token = values.get('STRAVA_REFRESH_TOKEN')
    if not refresh_token:
        raise RuntimeError(f"No STRAVA_REFRESH_TOKEN in {env_file}. Run authorize.py")

    expires_at = values.get('STRAVA_TOKEN_EXPIRES_AT') or '0'
    if not expires_at.isdigit():
        raise RuntimeError(
            f"STRAVA_TOKEN_EXPIRES_AT in {env_file} is not a number. Delete that line")

    access_token = values.get('STRAVA_ACCESS_TOKEN')
    if access_token and time.time() + REFRESH_BUFFER_SECONDS < int(expires_at):
        return access_token

    token_data = refresh_access_token(client_id, client_secret, refresh_token)
    save_strava_tokens(token_data, env_file)
    return token_data['access_token']


def strava_app(env_file='.env'):
    """Return (client_id, client_secret) for the Strava application."""
    return _require(env_file, 'STRAVA_CLIENT_ID', 'STRAVA_CLIENT_SECRET')


def wordpress_login(env_file='.env'):
    """Return the arguments needed to log in to WordPress."""
    url, username, password = _require(env_file, 'WP_URL', 'WP_USERNAME', 'WP_APP_PASSWORD')
    return {'wp_url': url, 'username': username, 'app_password': password}


def save_strava_tokens(token_data, env_file='.env'):
    """Save the tokens from a Strava token response.

    The file is replaced in one step, so an interruption leaves the old one,
    and ends up readable only by its owner.
    """
    try:
        updates = {
            'STRAVA_ACCESS_TOKEN': token_data['access_token'],
            'STRAVA_REFRESH_TOKEN': token_data['refresh_token'],
            # 0 makes the next run refresh
            'STRAVA_TOKEN_EXPIRES_AT': token_data.get('expires_at', 0),
        }
    except KeyError as e:
        raise RuntimeError(f"Strava's token response is missing {e}")

    path = os.path.realpath(env_file)
    try:
        with open(path) as f:
            lines = f.read().splitlines()

        missing = dict(updates)
        for i, line in enumerate(lines):
            match = re.match(r'\s*(?:export\s+)?(\w+)\s*=', line)
            if match and match.group(1) in updates:
                lines[i] = f"{match.group(1)}={updates[match.group(1)]}"
                missing.pop(match.group(1), None)
        lines += [f"{key}={value}" for key, value in missing.items()]

        _replace(path, '\n'.join(lines) + '\n')
    except OSError as e:
        raise RuntimeError(f"Could not save tokens to {env_file}: {e}")


def _replace(path, text):
    # mkstemp creates the file readable only by its owner
    handle, temporary = tempfile.mkstemp(dir=os.path.dirname(path), prefix='.env.')
    try:
        with os.fdopen(handle, 'w') as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _read(env_file):
    if not os.path.isfile(env_file):
        raise RuntimeError(f"Environment file not found: {env_file}")
    try:
        return dotenv_values(env_file, interpolate=False)
    except OSError as e:
        raise RuntimeError(f"Could not read {env_file}: {e}")


def _require(env_file, *names):
    values = _read(env_file)
    for name in names:
        if not values.get(name):
            raise RuntimeError(f"Add {name} to {env_file}")
    return tuple(values[name] for name in names)
