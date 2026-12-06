# RDK S100P setup checklist (offline, follow top to bottom)

Defaults are from the RDK **S100** docs; the S100P may differ. Items marked [CHECK] are unverified on our board.

## 1. Physical link Mac <-> board
- Cable: board **outer Ethernet port (eth1)** -> Mac USB/Thunderbolt Ethernet adapter.
- Power the board. First boot configures itself for ~45 s.
- On the Mac, find the adapter that went active:
  `for i in en4 en5 en6; do echo $i $(ifconfig $i | grep status); done`
- Give it a static IP on the board subnet (replace enX):
  `sudo networksetup -setmanual "Ethernet Adapter (enX)" 192.168.127.100 255.255.255.0`
- Undo later: `sudo networksetup -setdhcp "Ethernet Adapter (enX)"`
- macOS firewall does NOT need to be turned off (it only filters incoming connections; SSH from the Mac is outgoing).
- Keep VPN clients disconnected (a kill switch can block LAN traffic).

## 2. Login
```bash
ping -c3 192.168.127.10
ssh sunrise@192.168.127.10          # password: sunrise   (root/root also exists)
ssh-copy-id sunrise@192.168.127.10  # passwordless from now on
```
If ping fails: check the cable is in eth1 (eth0 = DHCP, gets its IP from a router), check the
adapter shows `status: active`, try the HDMI monitor + `ip -br a` on the board. [CHECK]

## 3. First-boot checks (on the board)
```bash
cat /etc/os-release; uname -a; python3 --version
ip -br a                       # note eth0/eth1/wlan0 names and IPs
df -h /; free -h
sudo srpi-config               # Wi-Fi, hostname, display, interfaces
```
Change the default passwords if the board is on a shared network.

## 4. Package mirrors (China)
```bash
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
python3 -m pip install --user uv     # uv via the mirror; GitHub downloads may be slow/blocked
```
apt: the board image ships D-Robotics sources; if slow, switch Ubuntu sources to
`mirrors.tuna.tsinghua.edu.cn` or `mirrors.aliyun.com`. [CHECK]

## 5. Deploy the repo (from the Mac)
```bash
rsync -a --exclude .venv --exclude .git --exclude logs --exclude reports --exclude ai_dev_log \
  ./ sunrise@192.168.127.10:reach_coach/
ssh sunrise@192.168.127.10 'cd ~/reach_coach && python3 -m venv --system-site-packages .venv \
  && .venv/bin/pip install pyyaml numpy opencv-python pytest && .venv/bin/python -m pytest -q tests'
```
`--system-site-packages` keeps the board's BPU runtime importable. pymycobot is only needed
for the myCobot fallback.

## 6. Second network for the AIRBOT P7 (P1)
The P7 is Ethernet-only at `192.168.25.201:50071`. eth1 is used by the Mac, so put the P7 on
**eth0** (or use a small switch on one port) and add an address:
```bash
sudo ip addr add 192.168.25.100/24 dev eth0     # temporary, lost on reboot
ping -c3 192.168.25.201
.venv/bin/pip install plan/wheels/arm_p7_sdk-1.2.8-py3-none-any.whl
.venv/bin/arm-p7-sdk version
```
Persistent: `nmcli con mod "<eth0 connection>" +ipv4.addresses 192.168.25.100/24 && nmcli con up "<eth0 connection>"`.
Then follow `P1_arm_quickstart.md` section 1.4 (read-only first, nobody in the workspace).

## 7. Done when
- [ ] `ssh sunrise@192.168.127.10` works without a password
- [ ] `pytest -q tests` green on the board
- [ ] P7 pings and `get_service_state()` returns valid
- [ ] Orbbec camera seen (`lsusb`) -> P2 notes
