# Run sheet: 04a, droplet and first login

Diagram: `epc-1-droplet-and-login.svg`. Log: `DEPLOY-LOG.md` (sections Droplet, Keys, Server setup).

Two windows, always labelled on screen: **LAPTOP** (prompt `sysadmin:~$`) and **DROPLET** (prompt `root@standard-logon:~#`, later `sysadmin@standard-logon:~$`). Give the droplet window a different colour from the laptop one. Typing a laptop command into the droplet window is an easy mistake and not worth teaching.

Every step follows the spine: **Flow** (the EPC shape being walked), **Say** (why it works), **Test** (the check that proves it), **Break and fix** (only where the diagram has an orange hexagon).

This episode is typed live. There are no typer files: it is all commands and a few clicks.

## Before recording

- Start clean: delete any old `standard-logon` droplet in DigitalOcean; remove its old line from `~/.ssh/known_hosts` with `ssh-keygen -R DROPLET_IP`; remove the old tutorial key from the DigitalOcean account (Settings, Security) so the episode creates it.
- Move `~/.ssh/id_ed25519_standard_logon` and its `.pub` out of the way (not delete) so step 1 makes a fresh one.
- Decide which key is the "wrong" one to tick for the break in step 4. Your old default key, `id_ed25519`, is already on the account and pre-ticked on the create form, which is exactly how it happened for real.

## 1. Make a dedicated key (LAPTOP)

- **Flow:** Person creates the droplet, with a key made first.
- **Type:** `ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_standard_logon -C "standard-logon tutorial droplet"`. Give it a passphrase.
- **Say:** one key per purpose, so a leak costs one server, not everything. ed25519 is short and strong. The comment (`-C`) is only a label, and it is what we will search for later. The passphrase is why the private key is safe if the laptop is stolen.
- **Test:** `ls ~/.ssh/id_ed25519_standard_logon*` shows two files, the private key and the `.pub`.
- **Never show** the private file. Only `cat ~/.ssh/id_ed25519_standard_logon.pub` goes on screen.

## 2. Give DigitalOcean the public half (LAPTOP, then browser)

- **Type:** `cat ~/.ssh/id_ed25519_standard_logon.pub`, copy it, and paste it at DigitalOcean, Settings, Security, Add SSH Key. Name it `standard-logon-laptop`.
- **Say:** the server only ever gets the public half. It can recognise you but never impersonate you.

## 3. Create the droplet (browser)

- **Flow:** Choose image and key, then Droplet is running.
- **Do:** London region, Ubuntu 26.04 LTS, Basic, 2 GB, hostname `standard-logon`. Under Authentication choose SSH Key.
- **Say:** why 26.04 and not 24.04: OpenSSL 3.5 is in the base, which the TLS episode needs for the hybrid post-quantum key exchange.
- **Break (EPC: Key refused):** leave the OLD default key ticked and the new one unticked. This is the real mistake, because the create form pre-ticks keys already on the account. Create the droplet.

## 4. First login, and the refusal (LAPTOP)

- **Flow:** Log in as root, then the XOR: Key refused.
- **Type:** `ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon root@DROPLET_IP`. Answer `yes` to the fingerprint question.
- **Expect:** `Permission denied (publickey).` and no passphrase prompt at all.
- **Say:** no passphrase prompt is the clue. The server never accepted the public key, so ssh never needed to unlock the private one.
- **Diagnose:** `SSH_AUTH_SOCK= ssh -v -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon root@DROPLET_IP 2>&1 | grep -E "Offering|Server accepts|Authentications|Permission"`. The key is offered and not accepted. Then plain `ssh -v root@DROPLET_IP` shows which key WAS accepted.
- **Fix (EPC: Add the key):** `ssh-copy-id -i ~/.ssh/id_ed25519_standard_logon.pub root@DROPLET_IP`. It logs in with the key the server does trust and appends the new one.
- **Say:** the desktop key agent holds many keys and answers silently. `SSH_AUTH_SOCK=` bypasses it, and `IdentitiesOnly=yes` stops ssh offering every key in turn (servers give up after about six).
- **Test:** the login from this step now asks for the passphrase and gets in. Banner shows Ubuntu 26.04.1 and updates waiting.

## 5. Baseline and updates (DROPLET, as root)

- **Flow:** Key accepted, Update and restart, Server is patched.
- **Type:** `lsb_release -d && openssl version`. Say what each line shows: 26.04.1 LTS and OpenSSL 3.5.x.
- **Type:** `apt update`, then `apt upgrade -y` (two separate commands).
- **Say:** a fresh image is already weeks out of date, and most of the waiting updates are security fixes. The last lines of the output explain themselves: some services restart, some are deferred, and the new kernel needs a restart.
- **Type:** `reboot`. Expect `client_loop: send disconnect: Broken pipe`, which is normal. Wait about a minute and log in again.

## 6. A named user with sudo (DROPLET, as root)

- **Flow:** Create sysadmin, Named user exists.
- **Type:** `adduser sysadmin`. Choose a password.
- **Break and fix:** at the "Full Name, Room Number, Work Phone" prompts, type real-looking details once on purpose. Show where they end up: `grep sysadmin /etc/passwd`. Every user on the machine can read that file, and it would be on camera. Fix: `usermod -c "" sysadmin`, and show the line again. Normal advice: press Enter through the prompts.
- **Type:** `usermod -aG sudo sysadmin`, then `id sysadmin`.
- **Say:** the `-a` matters. Without it, the user's other groups are replaced instead of added to.

## 7. Give that user the key (DROPLET, as root)

- **Flow:** Give it the key, Key is in place.
- **Type, one at a time:**
  - `install -d -m 700 -o sysadmin -g sysadmin /home/sysadmin/.ssh`
  - `grep 'standard-logon tutorial droplet' /root/.ssh/authorized_keys > /home/sysadmin/.ssh/authorized_keys`
  - `chown sysadmin:sysadmin /home/sysadmin/.ssh/authorized_keys && chmod 600 /home/sysadmin/.ssh/authorized_keys`
- **Say:** the comment we gave the key is how `grep` picks out only the tutorial key. Root may hold other keys, and sysadmin should get exactly one.
- **Test:** `ls -ld /home/sysadmin/.ssh /home/sysadmin/.ssh/authorized_keys` shows the owner and modes `drwx------` and `-rw-------`. `wc -l /home/sysadmin/.ssh/authorized_keys` says 1.

## 8. Test the new login in a second window (LAPTOP)

- **Flow:** Log in as sysadmin, XOR, Login works.
- **Type, in a NEW laptop terminal:** `SSH_AUTH_SOCK= ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon sysadmin@DROPLET_IP`.
- **Test:** you get in. Then `whoami` says `sysadmin` and `sudo whoami` says `root`.
- **Say:** the root window stays open as the safety net. If the new login had failed, root could still fix it. Never close the way in until the new way is proven.
- **Break and fix (EPC: Key is ignored):** before step 8, run `chmod 755 /home/sysadmin/.ssh` on the droplet. The login now fails with no explanation on the laptop. The reason is in the server's log: `journalctl -u ssh -n 5` (or `tail /var/log/auth.log`) says `Authentication refused: bad ownership or modes`. Fix: `chmod 700 /home/sysadmin/.ssh`, and retry. Say: wrong permissions make sshd silently ignore the key, on purpose, because a key anyone can edit is not a key.
- *Not yet proven on a droplet; do it on the rehearsal run before recording.*

## After recording

- DigitalOcean: power the droplet off, take a snapshot named `04a-after-login`, power it back on. Snapshots are the cheap reset between takes: restore, re-point DNS if the IP changed, go again.
- Tag when the rehearsal diff and a clean recording agree: `standard-logon-4a-droplet-and-login`.
- Next: `RUNSHEET-2-lock-down.md`, which starts from this snapshot with the root window still open.
