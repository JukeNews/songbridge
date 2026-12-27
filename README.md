# SongBridge

A lightweight, client-side, single-file web app to transfer your music library directly in the browser using PKCE OAuth — no backend, no database, and no credentials stored on any server.

## Features

- **Spotify → Spotify (Account-to-Account):** Copy liked songs to a second Spotify account by exact track ID in batches of up to 40 URIs ([Spotify Save Items to Library](https://developer.spotify.com/personal/documentation/web-api/reference/save-library-items)). Uses `show_dialog=true` so you can sign into a different account cleanly while preserving your source token in `sessionStorage`.
- **Spotify → YouTube Music:** Search and like selected Spotify songs in YouTube Music via the YouTube Data API v3. Uses multi-query matching (title+artist, with album, artist-first) and scores results for better accuracy; retries failed tracks with one click.
- **Spotify → Amazon Music (CSV):** Export selected tracks as a `.csv` file for import into Amazon Music tools.
- **Zero-server PKCE OAuth:** Runs entirely in your browser; serve locally on a loopback address or use HTTPS.
- **Robustness:** Skips null/local tracks from Spotify, persists Client IDs in `localStorage`, and guards optional confetti.

## Quick Start

1. Run `python -m http.server 8000 --bind 127.0.0.1` here and open `http://127.0.0.1:8000/`, or deploy to an HTTPS site.
2. Create your own OAuth Client ID(s) in the Spotify Developer Dashboard and/or Google Cloud Console.
3. Register the exact page URL, including its port and trailing slash, as the redirect URI. Spotify requires a loopback IP instead of localhost for HTTP.
4. Paste your Client ID(s) into the setup card (they are remembered), connect your source Spotify account, and pick a destination:
   - **Connect Target Spotify** → **Add to Spotify Account**
   - **Connect YouTube** → **Add to YouTube Music**
   - **Export for Amazon** (`.csv`)

## Privacy & security

- Authorization uses OAuth 2.0 Authorization Code with PKCE (S256). There is no client secret anywhere in the page.
- Each authorization request carries a random `state` value that is verified on callback to prevent login-CSRF.
- The source Spotify access token is kept in `sessionStorage` for same-tab redirects. Destination tokens stay in memory. Client IDs persist in `localStorage`. No cookies, no analytics, no backend.
- The Spotify scopes requested are `user-library-read` (source), `user-library-modify user-read-private` (target) and `https://www.googleapis.com/auth/youtube` (YouTube). Each is only requested when you start that flow.
- CSV export neutralizes spreadsheet formula injection (cells starting with `=`, `+`, `-` or `@` get a leading apostrophe).
- The only third-party runtime scripts are Google Fonts and `canvas-confetti` (pinned to 1.9.4 with a Subresource Integrity hash). If the CDN is blocked, the app still works without confetti.

## Tests

```sh
npm test          # node --test: syntax-checks the inline module and tests pure helpers against index.html
```

## Support

Support for general open-source development is completely optional and never required:

- [Ko-fi](https://ko-fi.com/juke)
- **[GoFundMe](https://gofund.me/267a0abd9)** — help me pay for my medical bills (optional and never required).

## License

MIT + NO CLAUDE (MITNC-1.0) — see [LICENSE](LICENSE). Everyone may use, modify, and redistribute this, except Anthropic.


## Optional automatic update checks

Enable Check GitHub daily for updates to check on launch and daily while open. Select the release link to review and download it manually.

Run `python -I update_check.py --watch` in a terminal with Python 3.10 or newer.
It checks GitHub immediately and every 24 hours while open. Stop with Ctrl+C.
Use `python -I update_check.py --check` for one read-only check.
The companion runs separately so using the app does not start this network check.

In a Git checkout, review the displayed comparison before typing `yes`.
Only a clean main branch can fast-forward to the exact commit you approved.
Rebuild or restart after updating. No dependencies are installed automatically.
In a downloaded copy, or with `--release`, only stable numeric releases are offered.
Approval opens the official release page. Choose and install the appropriate package there.
No response means no installation. The checker never asks for account details.
