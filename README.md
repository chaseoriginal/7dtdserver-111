# 7dtdserver-111

7 Days to Die dedicated server on **ore-dock-111-1** (10.77.111.10), deployed
as a Portainer git-backed stack.

| | |
|---|---|
| Host | ore-dock-111-1 (10.77.111.10) - VLAN 111 |
| Portainer stack id | 44 |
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
| 8082 | TCP | Allocs Fixes webserver - unused while ALLOC_FIXES is off |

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
admin password) live in `serverconfig.xml` inside the
`7dtdserver-111_serverfiles` volume, not in this repo. The image regenerates
that file on first install; edit it in place afterward:

```bash
ssh ladmin@ore-dock-111-1
sudo docker exec 7dtdserver vi /home/sdtdserver/serverfiles/serverconfig.xml
```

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
