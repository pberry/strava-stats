"""Tests for WordPress client."""
from unittest.mock import patch, MagicMock
import pytest
from wordpress import create_post


def test_posts_to_wordpress_with_correct_body():
    """POSTs to {wp_url}/wp-json/wp/v2/posts with correct body."""
    mock_response = MagicMock()
    mock_response.status_code = 201
    mock_response.json.return_value = {'id': 42, 'link': 'https://blog.example.com/?p=42'}

    with patch('wordpress.requests.post', return_value=mock_response) as mock_post:
        result = create_post(
            wp_url='https://blog.example.com',
            username='pat',
            app_password='xxxx',
            title='Weekly Activities',
            content='<h1>Report</h1>\n<p>Some content</p>',
        )

        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert call_args[0][0] == 'https://blog.example.com/wp-json/wp/v2/posts'
        assert call_args[1]['json']['title'] == 'Weekly Activities'
        assert call_args[1]['json']['status'] == 'publish'
        assert call_args[1]['auth'] == ('pat', 'xxxx')

    assert result == {'id': 42, 'link': 'https://blog.example.com/?p=42'}


def test_sends_content_unchanged():
    """Content is passed through to WordPress as-is (caller supplies HTML)."""
    mock_response = MagicMock()
    mock_response.status_code = 201
    mock_response.json.return_value = {'id': 1, 'link': 'https://blog.example.com/?p=1'}

    html_content = '<h1>Heading</h1>\n<p><strong>bold text</strong></p>\n<ul><li>Item</li></ul>'

    with patch('wordpress.requests.post', return_value=mock_response) as mock_post:
        create_post(
            wp_url='https://blog.example.com',
            username='pat',
            app_password='xxxx',
            title='Test',
            content=html_content,
        )

        assert mock_post.call_args[1]['json']['content'] == html_content


def test_raises_on_auth_failure():
    """Raises RuntimeError on 401 (auth failure)."""
    mock_response = MagicMock()
    mock_response.status_code = 401
    mock_response.text = 'Unauthorized'

    with patch('wordpress.requests.post', return_value=mock_response):
        with pytest.raises(RuntimeError, match="WordPress authentication failed"):
            create_post(
                wp_url='https://blog.example.com',
                username='pat',
                app_password='wrong',
                title='Test',
                content='Content',
            )


def test_raises_on_http_error():
    """Raises RuntimeError on other HTTP errors."""
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = 'Internal Server Error'

    with patch('wordpress.requests.post', return_value=mock_response):
        with pytest.raises(RuntimeError, match="WordPress API error.*500"):
            create_post(
                wp_url='https://blog.example.com',
                username='pat',
                app_password='xxxx',
                title='Test',
                content='Content',
            )
