# Deployment chunk: running log (14 Dec 2026)

Throw-away tutorial droplet. Purpose of this first pass: do the server setup once by hand, log everything, then write the EPC and run sheet from it and rehearse on a fresh droplet. Not yet a recorded episode.

## Droplet

- Name `standard-logon`, London, Ubuntu 26.04.1 LTS, 2 GB basic plan. IP 159.65.57.148 (throw-away, deleted at the end).
- Baseline: Ubuntu 26.04.1 LTS, OpenSSL 3.5.5. Fresh image already had 109 updates waiting (102 security); 101 after `apt update` on the first login.
- Why 26.04, not 24.04: OpenSSL 3.5 is in the base (24.04 has 3.0.13 and would need a source build). Hybrid X25519MLKEM768 is the default key exchange. Say "hybrid post-quantum key exchange", never "quantum-safe" (certificates are still classical).
- Known trap for the TLS episode: an old `ssl_ecdh_curve X25519:secp384r1:prime256v1;` line silently turns the hybrid group off, and `nginx -t` still passes.

## Keys (laptop)

1. Made a dedicated login key: `ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_standard_logon -C "standard-logon tutorial droplet"` (with a passphrase). Public half added to the DigitalOcean account as `standard-logon-laptop`.
2. **Mistake worth teaching:** the droplet was created with the OLD default key ticked, not the new one (the create form can pre-tick keys already on the account). Symptom: `Permission denied (publickey)` and no passphrase prompt, because the server never accepted the public key.
3. Diagnosis: `SSH_AUTH_SOCK= ssh -v -o IdentitiesOnly=yes -i KEY root@IP 2>&1 | grep -E "Offering|Server accepts|Authentications|Permission"` (key offered, not accepted). Then plain `ssh -v root@IP` showed which key WAS accepted (`id_ed25519`).
4. Fix without rebuilding: `ssh-copy-id -i ~/.ssh/id_ed25519_standard_logon.pub root@IP` (logs in with the trusted key, appends the new one).
5. **Agent lessons:** the desktop key agent held all nine keys and supplied the passphrase silently. `ssh-add -l` lists them; `ssh-add -D` empties the agent (the keyring reloads keys it finds in `~/.ssh`). Test a passphrase properly with `SSH_AUTH_SOCK= ssh -o IdentitiesOnly=yes -i KEY ...`. `IdentitiesOnly=yes` stops SSH offering every agent key one after another (servers give up after about six: "Too many authentication failures").
6. Tidied `~/.ssh`: moved 12 old key files (clubforge_deploy, docker_demo_deploy, four riverside pairs) to `~/.ssh/archive-14dec26/` instead of deleting. Kept `id_ed25519`, `id_ed25519_dbeaver`, `id_ed25519_standard_logon`, `config`, `known_hosts`. Cleared the agent. Checked the `emillar_v2` login still worked afterwards.

## Server setup, as root (first pass)

- `lsb_release -d && openssl version`: baseline above.
- `apt update`, then `apt upgrade -y`. The tail of the output explains itself: services restarted automatically, some deferred, and "restarting the system to load the new kernel will not be handled automatically".
- `reboot`; client shows `client_loop: send disconnect: Broken pipe` (expected). Logged back in after about a minute.
- `adduser sysadmin`. **Mistake worth teaching:** the optional "Full Name / Room / Phone" prompts were filled in with real details. They are stored in `/etc/passwd`, readable by every user, and would show on camera. Cleared with `usermod -c "" sysadmin`. Press Enter through them.
- `usermod -aG sudo sysadmin` (the `-a` matters: without it the user's other groups are replaced). Checked with `id sysadmin`.
- SSH key for the new user, tutorial key only:
  - `install -d -m 700 -o sysadmin -g sysadmin /home/sysadmin/.ssh`
  - `grep 'standard-logon tutorial droplet' /root/.ssh/authorized_keys > /home/sysadmin/.ssh/authorized_keys`
  - `chown sysadmin:sysadmin /home/sysadmin/.ssh/authorized_keys && chmod 600 /home/sysadmin/.ssh/authorized_keys`
  - `ls -ld` on both and `wc -l` (1 line) to check owner, mode and content. Wrong permissions make sshd silently ignore the key.
- **Tested the new login in a second window before touching anything else:** `SSH_AUTH_SOCK= ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon sysadmin@IP`. Worked. The root window stays open as the safety net.

## Security notice on login: CVE-2026-122155 (cloud-init)

- Both this droplet and the `emillar_v2` server (emillar-v2-bluegreen) print a notice: cloud-init mitigated CVE-2026-122155 during package upgrade; run `sudo cloud-init query ds` to see whether any sensitive data (`admin_pass`) should be changed.
- What it is: with an OpenStack config drive, `admin_pass` was stored unredacted in the world-readable `/run/cloud-init/instance-data.json`, so any local user could read the instance administrator password. Fixed in cloud-init 26.2.1.
- On this droplet: `sudo cloud-init query ds.meta_data.admin_pass` printed a value (root can read the sensitive copy; that alone is not the leak). The same query WITHOUT sudo raised a TypeError, because for an ordinary user the data is a string placeholder, not a dict. Confirmed: `python3 -c "import json;d=json.load(open('/run/cloud-init/instance-data.json'));print(type(d['ds']['meta_data']).__name__)"` also failed because `d['ds']` itself is already a string. Conclusion: the mitigation is working here; ordinary users cannot read the password.
- **`emillar_v2` checked (15 Dec):** as a normal user on emillar-v2-bluegreen, `type(d['ds']).__name__` printed `str`, so the password is NOT readable by ordinary users there either. Nothing to rotate. Removed the notice with `sudo rm /etc/update-motd.d/93-cve-cloud-init`. That server still has updates waiting and needs a restart (Peter's call).

## Still to do on the droplet

- UFW firewall: allow SSH only first, then enable.
- `sshd` hardening: `PermitRootLogin no`, `PasswordAuthentication no`; test with a second window before closing the root session.
- Remove the old default key from `/root/.ssh/authorized_keys` (root login will be disabled anyway).
- Then the application: nginx, gunicorn, systemd, TLS with the post-quantum check.

## Ideas for the episode ("things that go wrong")

Wrong key ticked at creation; agent hides the passphrase prompt; agent offers too many keys; wrong permissions on `authorized_keys`; locking yourself out by closing the root window before testing; personal details in the `adduser` prompts; reading and testing a security notice.
