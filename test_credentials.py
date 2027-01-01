"""Tests for credentials, using temporary .env files and a fake Strava."""
import os
import stat
from pathlib import Path
from unittest.mock import patch

import pytest

from credentials import (
    save_strava_tokens, strava_access_token, strava_app, wordpress_login,
)

NOW = 1_700_000_000
APP = "STRAVA_CLIENT_ID=12345\nSTRAVA_CLIENT_SECRET=shh\n"
NEW = {'access_token': 'new_access', 'refresh_token': 'new_refresh', 'expires_at': NOW + 21600}


def _env(text):
    Path('.env').write_text(text)


def _tokens(expires_at):
    return (APP + "STRAVA_ACCESS_TOKEN=old_access\nSTRAVA_REFRESH_TOKEN=old_refresh\n"
            f"STRAVA_TOKEN_EXPIRES_AT={expires_at}\n")


@pytest.fixture(autouse=True)
def clock():
    with patch('credentials.time.time', return_value=NOW):
        yield


@pytest.fixture
def strava():
    with patch('credentials.refresh_access_token', return_value=NEW) as fake:
        yield fake


def test_a_current_token_is_used_as_is(strava):
    _env(_tokens(NOW + 3600))

    assert strava_access_token() == 'old_access'
    strava.assert_not_called()


@pytest.mark.parametrize('expires_at', [NOW - 10, NOW + 200, ''])
def test_an_expiring_token_is_refreshed_and_saved(strava, expires_at):
    _env(_tokens(expires_at))

    assert strava_access_token() == 'new_access'
    strava.assert_called_once_with('12345', 'shh', 'old_refresh')
    # the saved values are what the next run uses
    assert strava_access_token() == 'new_access'
    strava.assert_called_once()
    assert 'STRAVA_REFRESH_TOKEN=new_refresh\n' in Path('.env').read_text()


def test_the_shell_environment_is_ignored(strava, monkeypatch):
    monkeypatch.setenv('STRAVA_ACCESS_TOKEN', 'from_shell')
    _env(_tokens(NOW + 3600))

    assert strava_access_token() == 'old_access'


def test_saving_keeps_other_lines_and_adds_missing_ones():
    _env("# my settings\nWP_APP_PASSWORD=ab$c d")  # no final newline

    save_strava_tokens(NEW)

    assert Path('.env').read_text() == (
        "# my settings\nWP_APP_PASSWORD=ab$c d\n"
        "STRAVA_ACCESS_TOKEN=new_access\nSTRAVA_REFRESH_TOKEN=new_refresh\n"
        f"STRAVA_TOKEN_EXPIRES_AT={NOW + 21600}\n")


def test_saving_makes_the_file_private():
    _env(APP)
    os.chmod('.env', 0o644)

    save_strava_tokens(NEW)

    assert stat.S_IMODE(os.stat('.env').st_mode) == 0o600


def test_an_interrupted_save_leaves_the_old_file():
    _env(APP)

    with patch('credentials.os.replace', side_effect=OSError('disk full')):
        with pytest.raises(RuntimeError, match='disk full'):
            save_strava_tokens(NEW)

    assert Path('.env').read_text() == APP
    assert os.listdir('.') == ['.env']


def test_saving_through_a_link_updates_the_real_file():
    Path('real.env').write_text(APP)
    os.symlink('real.env', '.env')

    save_strava_tokens(NEW)

    assert os.path.islink('.env')
    assert 'new_access' in Path('real.env').read_text()


def test_wordpress_login():
    _env("WP_URL=https://blog.example.com\nWP_USERNAME=someone\nWP_APP_PASSWORD=ab$c defg\n")

    assert wordpress_login() == {
        'wp_url': 'https://blog.example.com',
        'username': 'someone',
        'app_password': 'ab$c defg',
    }


@pytest.mark.parametrize('read, text, message', [
    (wordpress_login, "WP_URL=https://blog.example.com\n", 'Add WP_USERNAME to .env'),
    (strava_app, "", 'Add STRAVA_CLIENT_ID to .env'),
    (strava_access_token, APP, 'STRAVA_REFRESH_TOKEN.*authorize.py'),
    (strava_access_token, _tokens('soon'), 'STRAVA_TOKEN_EXPIRES_AT'),
])
def test_missing_or_garbled_values_say_what_to_do(read, text, message):
    _env(text)

    with pytest.raises(RuntimeError, match=message):
        read()


def test_a_missing_file_says_so():
    with pytest.raises(RuntimeError, match='Environment file not found'):
        wordpress_login()
