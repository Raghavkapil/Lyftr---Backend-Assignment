from collections import defaultdict

http_requests_total = defaultdict(int)
webhook_requests_total = defaultdict(int)

def inc_http(path, status):
    http_requests_total[(path, status)] += 1

def inc_webhook(result):
    webhook_requests_total[result] += 1

def render_metrics():
    lines = []
    for (path, status), v in http_requests_total.items():
        lines.append(
            f'http_requests_total{{path="{path}",status="{status}"}} {v}'
        )
    for result, v in webhook_requests_total.items():
        lines.append(
            f'webhook_requests_total{{result="{result}"}} {v}'
        )
    return "\n".join(lines)
