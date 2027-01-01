"""WordPress client for posting via REST API."""
import requests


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
