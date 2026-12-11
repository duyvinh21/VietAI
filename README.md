# VietAI

VietAI is a multilingual Vietnamese learning assistant built with Python, Gradio and Gemini.

## Deploy on Render

This repository contains the app source in `VietAI_deploy_source.zip` and a Render Blueprint in `render.yaml`.

1. In Render, choose **New → Blueprint** and connect this GitHub repository.
2. Render reads `render.yaml` and prepares the free web service.
3. Add `GEMINI_API_KEY` in the service Environment settings. Do not commit API keys to GitHub.
4. Deploy. Render will assign a public HTTPS `onrender.com` URL.

The app stores translation history separately by browser session on the running instance. Render Free has ephemeral storage and may spin down after inactivity, so history and generated audio are not guaranteed to survive restarts or redeploys.

## Source archive

`VietAI_deploy_source.zip` contains the application source. Render extracts it during the build step.
