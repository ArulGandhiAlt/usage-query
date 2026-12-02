"""HTTP transport that keeps provider credentials on their intended origin."""
import urllib.error
import urllib.parse
import urllib.request


def _origin(url):
    parsed = urllib.parse.urlsplit(url)
    default_port = {"http": 80, "https": 443}.get(parsed.scheme)
    return parsed.scheme, parsed.hostname, default_port if parsed.port is None else parsed.port


class _SameOriginRedirect(urllib.request.HTTPRedirectHandler):
    """Reject cross-origin redirects before sending any follow-up request."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if _origin(req.full_url) != _origin(newurl):
            raise urllib.error.HTTPError(req.full_url, code, "Cross-origin redirect refused", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def urlopen(request, timeout):
    """Open a provider request with a per-call redirect policy."""
    return urllib.request.build_opener(_SameOriginRedirect()).open(request, timeout=timeout)
