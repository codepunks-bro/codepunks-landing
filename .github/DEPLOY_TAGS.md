# Deploy by tag

This repository deploys to production using GitHub Actions workflow `.github/workflows/deploy-on-tag.yml`.

## Required GitHub Secrets

- `DEPLOY_HOST` - server host, for example `95.143.191.206`
- `DEPLOY_USER` - SSH user, for example `root`
- `DEPLOY_PORT` - SSH port, usually `22`
- `DEPLOY_PATH` - deploy directory on server, for example `/var/www/landing`
- `DEPLOY_SSH_PRIVATE_KEY` - private SSH key in OpenSSH format

## Trigger deploy

Push a tag starting with `v`:

```bash
git tag v1.0.0
git push origin v1.0.0
```

The workflow will sync `index.html` and `assets/` to the server and reload `nginx`.
