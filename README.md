# VietAI

VietAI is a multilingual Vietnamese learning assistant built with Python, Gradio and Gemini.

## Deploy on Render (Free)

1. In Render, choose **New → Blueprint**.
2. Connect this public GitHub repository: `duyvinh21/VietAI`.
3. Render reads the root `render.yaml` and builds the service.
4. In the service's **Environment** settings, set `GEMINI_API_KEY` to your Gemini API key. Never commit API keys or a local `.env` file to GitHub.
5. Deploy. Render assigns a public HTTPS address ending in `.onrender.com`.

The build script verifies and extracts `VietAI_deploy_source.zip`, then installs the Python requirements. It also preserves the browser session when the chat window is cleared.

## Important notes

- The GitHub repository and the website are public. The Gemini API key must remain in Render's environment variables.
- Public visitors can send requests through the website using your Gemini API quota. Set usage limits/budget alerts in your Google AI account before sharing the site widely.
- Translation history is separated by browser session, but is stored on the app instance's local filesystem.
- Render Free can spin down when idle and its filesystem is ephemeral. Session history and generated audio are not guaranteed to survive restarts or redeploys.
- This is a public beta. Do not enter sensitive personal or medical information into the app.
