"""WordPress client for posting via REST API."""
import os
import requests
from dotenv import load_dotenv


def create_post(wp_url, username, app_password, title, content):
    """Create a published post on WordPress. `content` must already be HTML."""
    response = requests.post(
        f"{wp_url}/wp-json/wp/v2/posts",
        auth=(username, app_password),
        json={
            'title': title,
            'content': content,
            'status': 'publish',
        },
    )

    if response.status_code == 401:
        raise RuntimeError(
            f"WordPress authentication failed. Response: {response.text}"
        )

    if response.status_code != 201:
        raise RuntimeError(
            f"WordPress API error with status {response.status_code}. "
            f"Response: {response.text}"
        )

    data = response.json()
    return {'id': data['id'], 'link': data['link']}


def load_wp_credentials(env_file='.env'):
    """Load WordPress credentials from .env file."""
    load_dotenv(env_file, override=True)

    wp_url = os.getenv('WP_URL')
    username = os.getenv('WP_USERNAME')
    app_password = os.getenv('WP_APP_PASSWORD')

    if not wp_url:
        raise RuntimeError(f"WP_URL not found in {env_file}")
    if not username:
        raise RuntimeError(f"WP_USERNAME not found in {env_file}")
    if not app_password:
        raise RuntimeError(f"WP_APP_PASSWORD not found in {env_file}")

    return {
        'wp_url': wp_url,
        'username': username,
        'app_password': app_password,
    }
