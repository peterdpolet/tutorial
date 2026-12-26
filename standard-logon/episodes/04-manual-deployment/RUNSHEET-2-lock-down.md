# Run sheet: 04b, locking the server down

Diagram: `epc-2-lock-down.svg`. Log: `DEPLOY-LOG.md` (section Firewall and SSH hardening).

Starts from snapshot `04a-after-login`, with the root window still open and a sysadmin window logged in. Windows as in sheet 1: **LAPTOP**, **DROPLET** (now as `sysadmin`, using `sudo`).

Typer file: `script-1-hardening.txt` types `10-hardening.conf` (three lines) in VS Code on the laptop. Everything else is typed live.

## Before recording

- Restore the `04a-after-login` snapshot, log in as root in one window and as sysadmin in another.
- On the laptop, an empty `10-hardening.conf` open in VS Code, saved in a scratch folder (not in the repo).

## 1. Look at the firewall (DROPLET)

- **Flow:** Look at the firewall, Firewall is off.
- **Type:** `sudo ufw status verbose`.
- **Expect:** `Status: inactive`.
- **Say:** `ufw` is installed on a fresh droplet but switched off. Nothing is filtering anything yet.

## 2. Allow SSH first, then enable (DROPLET)

- **Flow:** Allow SSH, then enable, Firewall is on.
- **Type:** `sudo ufw allow OpenSSH`, and read the answer (port 22, IPv4 and IPv6). Then `sudo ufw enable` and answer `y`.
- **Say:** the order is the whole lesson. Enable first and the firewall blocks your own session's way back in. A running session survives (it is already established), but nothing new can connect.
- **Test:** `sudo ufw status verbose` shows `Default: deny (incoming), allow (outgoing)` and OpenSSH allowed.

## 3. Test a NEW login (LAPTOP)

- **Flow:** Test a NEW login, New login works.
- **Type, in a new laptop terminal:** `SSH_AUTH_SOCK= ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon sysadmin@DROPLET_IP`.
- **Say:** an existing session proves nothing, because a firewall only filters new connections. Always test the way in with a new connection.

## 4. Read the SSH rules (DROPLET)

- **Flow:** Read the SSH rules, Root login is allowed.
- **Type:** `sudo sshd -T | grep -E '^(permitrootlogin|passwordauthentication|kbdinteractiveauthentication) '`.
- **Expect:** `permitrootlogin yes` (the real hole), and the two password settings `no` already (DigitalOcean's default).
- **Say:** `sshd -T` prints the settings the server is *really* using after all its files are merged, not what one file says.

## 5. Write and install the drop-in file (LAPTOP, then DROPLET)

- **Flow:** Add the drop-in file, File is in place.
- **Typer:** types `10-hardening.conf`: `PermitRootLogin no`, `PasswordAuthentication no`, `KbdInteractiveAuthentication no`.
- **Type (LAPTOP):** `SSH_AUTH_SOCK= scp -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon 10-hardening.conf sysadmin@DROPLET_IP:~/`.
- **Type (DROPLET):** `sudo install -m 644 -o root -g root ~/10-hardening.conf /etc/ssh/sshd_config.d/10-hardening.conf`.
- **Say:** sshd uses the FIRST value it finds and reads that folder in name order, so `10-` beats DigitalOcean's `50-cloud-init.conf`. A drop-in beats editing the main file, because package updates never overwrite it.
- **Say:** the file goes to the home folder first because `sysadmin` cannot write into `/etc`. `install` then copies it into place and sets the owner and mode in one step.

## 6. Check the syntax (DROPLET)

- **Flow:** Check the syntax, Settings are valid.
- **Type:** `sudo sshd -t`, and then `sudo sshd -T | grep -E '^permitrootlogin '`.
- **Expect:** `sshd -t` prints nothing (silent is valid). `sshd -T` now says `permitrootlogin no`.
- **Say:** this is the trap. The CHECK says no, but the running server was not told.

## 7. Test root login, and the forgotten reload (LAPTOP)

- **Flow:** Test root login, then the XOR: Root still gets in.
- **Type:** `SSH_AUTH_SOCK= ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon root@DROPLET_IP`.
- **Break (EPC: Root still gets in):** root logs straight in. A checked config is not a live config.
- **Fix (EPC: Reload SSH):** on the droplet, `sudo systemctl reload ssh`. Say: reload, not restart, because reload keeps existing sessions alive.
- **Test:** the root login again now gives `Permission denied (publickey).` and a fresh `sysadmin` login still works. The login test is what proves it, never the config.

## 8. Trim root's keys (DROPLET)

- **Flow:** Root is refused, Trim root's keys, Server is locked down.
- **Type:** `sudo sed -i '/standard-logon tutorial droplet/!d' /root/.ssh/authorized_keys`, then `sudo wc -l /root/.ssh/authorized_keys`.
- **Expect:** `1`.
- **Say:** `!d` means delete every line that does NOT match, so only the tutorial key survives. Root can no longer be entered at all, but trimming the key list keeps even the file clean.
- **Say:** keep one sysadmin window open as the safety net while changing SSH. Close the root window only now.

## After recording

- Snapshot `04b-after-lockdown` (power off, snapshot, power on).
- Tag: `standard-logon-4b-lock-down`.
- Next: `RUNSHEET-3-app-on-the-server.md`.
