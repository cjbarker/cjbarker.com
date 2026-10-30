# cjbarker.com

Personal website built with [hugo](https://gohugo.io/getting-started/usage/) (extended, v0.123+) using the custom mid-century modern theme `cjb-mcm` for generating and serving https://cjbarker.com

The redesign plan lives in [design/redesign.md](design/redesign.md).

## Drafting Blog Article
```
hugo new blog/my-new-post.md
```
New posts are created as drafts; remove `draft = true` to publish.

## Home Page
The home page intro, tagline and section cards are edited in `content/_index.md`.

## Analytics
[Umami Cloud](https://cloud.umami.is). Set `params.umami.websiteId` in `config.toml`. The script is only included in production builds (`hugo`), not `hugo server`.

## Testing
```bash
hugo server --bind 0.0.0.0 --port 8000 --buildFuture --logLevel debug
```
Access server locally with support of LiveReload request debug enabled: [http://localhost:8000/?debug=LR-verbose](http://localhost:8000/?debug=LR-verbose)


## Deployment
Build the static site via Hugo, which will create directory 'public' for copying contents to hosting endpoint.

```bash
hugo
./deploy.sh
```
