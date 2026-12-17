# Live2D delivery

The jellyfish character keeps its original rig, expressions, physics and layout.
The two 8192px PNG atlases (32,651,541 bytes) are delivered as 4096px WebP
atlases (2,076,102 bytes). The original PNGs remain in the source tree.

Recreate each atlas with FFmpeg (libwebp):

```sh
ffmpeg -i texture_00.png -vf scale=4096:4096:flags=lanczos -c:v libwebp -quality 92 -compression_level 6 texture_00.webp
```

Use the first 12 hexadecimal SHA-256 characters in the output filename and
update `FileReferences.Textures` in the model3 manifest. The moc3 is unchanged;
its filename also includes its SHA-256 prefix.

Hashed model assets use one-year immutable browser caching. The model manifest
and HTML revalidate so deployments are discovered. Unversioned static assets
cache for five minutes and retain ETag validation. API and event streams use
`no-store`.

Validation: render the character at the normal speaking-page size, navigate
away/back, reload, and check the expression/physics loading errors as well as
the response cache headers. The smaller atlases reduce decoded RGBA texture
memory from 512 MiB to 128 MiB before mipmaps and driver overhead.

## Caddy moc3 compression

Production on port 8443 uses container `cet-shanghai-gateway`. Its configuration
is `/opt/cet-agent/releases/20261102-a8ca2a8/deployment/Caddyfile`, bind-mounted
at `/etc/caddy/Caddyfile`. Keep the existing site-wide `encode zstd gzip` and
add the following matcher and encoder immediately before it, inside the same
site block:

```caddyfile
@moc path_regexp moc ^/vocab/models/.*[.]moc3$
encode @moc zstd gzip {
    match {
        header Content-Type application/octet-stream*
    }
}
encode zstd gzip
```

The regular expression includes nested model directories such as `jellyfish/`
and hashed moc3 filenames. The glob `/vocab/models/*.moc3` did not match the
nested production asset. The additional encoder applies only to moc3 responses
under this directory with the binary MIME type; existing API/SSE handling and
the original encoder stay unchanged.

Before editing, back up the host file. Edit the existing file in place so its
file bind mount retains the updated contents:

```sh
config=/opt/cet-agent/releases/20261102-a8ca2a8/deployment/Caddyfile
sudo cp -p "$config" "$config.backup-$(date -u +%Y%m%dT%H%M%SZ)"
```

After inserting the rule, validate and reload only Caddy; do not restart web:

```sh
sudo docker exec cet-shanghai-gateway caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile &&
sudo docker exec cet-shanghai-gateway caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
```

Verified on 2026-11-04 with Caddy v2.11.7. The original configuration backup is
`/opt/cet-agent/releases/20261102-a8ca2a8/deployment/Caddyfile.backup-moc-20261104T084759683126Z`.
Validation and reload succeeded, and the runtime configuration contained both
the scoped encoder and the original encoder. Web was not restarted.

The public `/vocab/models/jellyfish/星月水母.moc3` was downloaded once with
`Accept-Encoding: identity` and again with `Accept-Encoding: gzip`:

| Check | Observed result |
| --- | --- |
| HTTP status | 200 |
| Content-Type | `application/octet-stream` |
| Compressed response | `Content-Encoding: gzip`, `Vary: Accept-Encoding` |
| Identity body | 8,809,856 bytes |
| Gzip body transferred | 4,501,009 bytes |
| Transfer reduction | 48.91% |
| Decompressed body | 8,809,856 bytes; complete gzip stream |
| Integrity | Identity and decompressed SHA-256 matched |

SHA-256 of both the identity body and decompressed gzip body:

```text
a02442e31d2e5b5b8e600c8e33b9c31ba02d7a3aa042e078d3a106f73a8c161e
```

For later deployments, use the current manifest's `FileReferences.Moc` path
when repeating this comparison. Count the compressed response body before
decompression, then compare its decompressed SHA-256 with the identity body.
