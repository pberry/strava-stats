"""Tests for Strava authentication."""
from unittest.mock import patch, Mock

import pytest
import requests

from auth import refresh_access_token


def test_refresh_token_returns_access_token():
    """Returns new access token when refreshing with valid refresh token."""
    response = Mock(status_code=200)
    response.json.return_value = {'access_token': 'new_access', 'refresh_token': 'new_refresh'}

    with patch('auth.requests.post', return_value=response) as mock_post:
        result = refresh_access_token('id', 'secret', 'old_refresh')

    assert result['access_token'] == 'new_access'
    assert mock_post.call_args.kwargs['data']['refresh_token'] == 'old_refresh'


@pytest.mark.parametrize('status', [400, 401])
def test_a_rejected_refresh_token_points_to_authorize(status):
    with patch('auth.requests.post', return_value=Mock(status_code=status, text='invalid')):
        with pytest.raises(RuntimeError, match='authorize.py'):
            refresh_access_token('id', 'secret', 'revoked')


def test_a_network_failure_is_explained():
    with patch('auth.requests.post', side_effect=requests.ConnectionError('offline')):
        with pytest.raises(RuntimeError, match='Could not reach Strava: offline'):
            refresh_access_token('id', 'secret', 'token')
