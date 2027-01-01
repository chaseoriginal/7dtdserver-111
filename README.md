# 7dtdserver-111

7 Days to Die dedicated server on **ore-dock-111-1** (10.77.111.10), deployed
as a Portainer git-backed stack.

| | |
|---|---|
| Host | ore-dock-111-1 (10.77.111.10) - VLAN 111 |
| Portainer stack id | 48 |
| Portainer endpoint | 6 (`dock-111-1`, standalone Docker) |
| Portainer server | ore-dock-110-1 |
| Image | `vinanrra/7dtd-server` (pinned by digest) |
| Game branch | `stable` |
| Mods | none (vanilla) |
| Exposure | LAN-only - game ports bind to 10.77.111.10, no router forward |

## Connection

Players connect to **10.77.111.10** on the default game port **26900**
(TCP + UDP). The server is not reachable from the internet.

Ports published:

| Port | Protocol | Purpose |
|---|---|---|
| 26900 | TCP + UDP | Game traffic (required) |
| 26901 | UDP | Game traffic (required) |
| 26902 | UDP | Game traffic (required) |

Ports 8080 (game web dashboard), 8081 (telnet) and 8082 (Allocs Fixes
webserver) are deliberately **not** published - the dashboard is disabled and
ALLOC_FIXES is off.

## Volumes

All server state is in named Docker volumes, so nothing depends on a host
path layout:

| Volume | Container path | Contents |
|---|---|---|
| `7dtdserver-111_data` | `/home/sdtdserver/.local/share/7DaysToDie` | World saves, maps |
| `7dtdserver-111_lgsm` | `/home/sdtdserver/lgsm/config-lgsm/sdtdserver` | LinuxGSM config |
| `7dtdserver-111_serverfiles` | `/home/sdtdserver/serverfiles` | `serverconfig.xml` etc. |
| `7dtdserver-111_log` | `/home/sdtdserver/log` | Server logs |
| `7dtdserver-111_backups` | `/home/sdtdserver/lgsm/backup` | Daily 05:00 backups |

## Configuration

The compose file references `${VAR}`; the real values live in the Portainer
stack environment. See `.env.example` for the keys and their meaning.

To change a setting, edit the Portainer stack environment and redeploy, or
push a change to this repo - Portainer polls it every 15 minutes.

### Game settings

Server-side gameplay settings (server name, MOTD, difficulty, player slots,
admin password) live in `sdtdserver.xml` inside the
`7dtdserver-111_serverfiles` volume, not in this repo. **That is the file the
game actually reads** - LinuxGSM launches the server with
`-configfile=/home/sdtdserver/serverfiles/sdtdserver.xml`. The game also keeps
a separate `serverconfig.xml`; keep both in sync if you edit either.

The image regenerates these files on first install; edit them in place
afterward:

```bash
ssh ladmin@ore-dock-111-1
sudo docker exec 7dtdserver vi /home/sdtdserver/serverfiles/sdtdserver.xml
```

### Epic EOS outage workaround (Steam-only)

Epic's Online Services auth is refusing new dedicated servers. A fresh server
downloads and installs fine, then quits seconds into the boot with:

```
ERR [EOS] Failed creating DeviceId: OperationWillRetry
ERR Error starting dedicated server: Failed initializing cross platform user:
ERR NoLoginTicket:
```

This is an upstream Epic outage (reported from 2026-12-28, no announced fix),
not a misconfiguration of this stack. The game retries every ~5 minutes and
fails each time.

The workaround is to run the server **Steam-only**, skipping Epic entirely:

- `platform.cfg`: `crossplatform=NONE`, `serverplatforms=Steam,LAN`
- `sdtdserver.xml` and `serverconfig.xml`: `EACEnabled=false`,
  `ServerAllowCrossplay=false`

The game rewrites `platform.cfg` on install/update, so a one-time edit is not
durable. The `config-init` sidecar in `docker-compose.yml` re-asserts all of
it on every start.

**Trade-off:** the server is Steam-only, so console players on Xbox and
PlayStation cannot join. Steam players are unaffected. Revert the workaround
(remove the `config-init` service) once Epic fixes the outage.

The same settings are also written into the LinuxGSM instance config
(`7dtdserver-111_lgsm` volume, `sdtdserver.cfg`) as `startparameters`, which
adds `-crossplatform=None -serverplatforms=Steam,LAN` to the launch line.

### Adding mods later

Set the relevant `*_UPDATE=YES` and the mod flag to `YES` in the stack
environment, with `UPDATE_MODS=YES`. Undead Legacy and Darkness Falls are
mutually exclusive - the image installs only one. BepInEx is required for
Undead Legacy.

## Operations

```bash
# log tail
ssh ladmin@ore-dock-111-1 'sudo docker logs -f 7dtdserver'

# server console
ssh ladmin@ore-dock-111-1 'sudo docker exec -it 7dtdserver /bin/bash'

# restart
ssh ladmin@ore-dock-111-1 'sudo docker restart 7dtdserver'

# update game files to the latest branch: set START_MODE=3, redeploy,
# then set it back to 1 and redeploy again.
```

## Update flow

Portainer polls this repo every 15 minutes and redeploys on a new commit.
