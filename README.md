# Local Share HUB
Share files, chat and sync code across a lab LAN or Wi-Fi.

## Run locally
    pip install -r requirements.txt
    python app.py
Open the printed address on other PCs in the same network and enter the PIN.
The current PIN is displayed in the website header and rotates every 60 minutes. Anyone who can access the site can see the PIN and join the room.

## Deploy the frontend to Netlify
Netlify serves the static frontend; it cannot run this Flask/Socket.IO backend. Deploy this project directory as the Netlify base directory. The included `netlify.toml` builds the HTML and static assets into `netlify-dist/`.

1. Deploy the frontend to Netlify.
2. Set `window.LABSHARE_BACKEND_URL` in `static/config.js` to the HTTPS URL of your separately hosted Flask backend, then redeploy the frontend.
3. On the backend host, set `LAB_CORS_ORIGINS` to the exact Netlify site origin (for example, `https://your-site.netlify.app`). For multiple origins, separate them with commas.
4. Use a backend host that supports persistent WebSocket connections. Give users the frontend URL and the backend's room PIN.

The backend still needs to be running for sign-in, uploads, file downloads, chat, clipboard sync, and online-user updates. This configuration prepares the frontend/backend connection; it does not deploy either service for you.

## Notes
- Allow Python through the firewall (private network) on the server PC.
- Wi-Fi with "client isolation" blocks PC-to-PC access.
- Uses plain HTTP: do not share passwords or private files. Get lab staff permission.
- The displayed room PIN is public; do not use it as protection for private content.
- Chat and clipboard reset on restart; files stay in `uploads/`.
