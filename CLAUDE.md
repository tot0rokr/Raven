# Raven 작업 지침

Raven(Remote Access to Virtual Environment Nodes): tmux처럼 쓰는 지속형 X 데스크톱 CLI. 이전 이름은 vdesk다(2026-10-23 이전 커밋과 그때 만든 세션). 개요는 [README.md](./README.md), 서버와 클라이언트 준비는 [docs/install.md](./docs/install.md), 사용법은 [docs/usage.md](./docs/usage.md), addon 작성은 [docs/addons.md](./docs/addons.md), 메뉴는 [docs/menu.md](./docs/menu.md).

## 파일

- `raven`: 호스트 CLI (POSIX sh + `local`). `docker run` 옵션, 세션 label 규칙, addon 조립 빌드가 모두 여기 있다. `~/.local/bin/raven`이 이 파일을 가리키는 symlink다. `doctor`는 `docs/install.md`의 서버 준비 항목을 읽기만 해서 점검하고, `uninstall`은 그 문서의 "Raven이 만들고 바꾸는 것"을 지운다.
- `Dockerfile`, `rootfs/`: core 이미지 (`raven-core:latest`). 앱을 넣지 않는다.
  - 첫 단계(`xmonad-build`)에서 `xmonad/xmonad.hs`를 GHC로 컴파일해 `xmonad-x86_64-linux`만 최종 이미지에 복사한다.
  - 둘째 단계(`tint2-build`)에서 Ubuntu의 tint2 소스 패키지에 `tint2/*.patch`를 `debian/patches`로 얹어 `<Ubuntu 버전>+raven1` 패키지를 만들고, 최종 이미지는 apt의 `tint2` 대신 이 `.deb`를 설치한다. `tint2/process-first-root-event.patch`: tint2 17.0.1은 루트 창의 첫 속성 변경 이벤트를 처리하지 않고 버려서(`main.c`의 `got_root_win` 분기 뒤 `else if`), 그 이벤트가 새 창의 `_NET_CLIENT_LIST` 변경이면 다음 창이 생기거나 닫힐 때까지 그 창 버튼이 작업표시줄에 없었다. upstream(o9000/tint2)은 2022년부터 멈춰 있어 고쳐지지 않았다.
  - `rootfs/usr/local/bin/raven-entrypoint`: Xvnc, D-Bus 세션 버스, 창 관리자(`RAVEN_WM`: xmonad 또는 openbox), 시작 명령. 버스 주소는 `Dockerfile`의 `ENV DBUS_SESSION_BUS_ADDRESS`로 고정해서 `docker exec` 셸도 같은 버스를 쓴다.
  - `rootfs/usr/local/bin/raven-menu`: 메뉴 생성기 (규칙 + .desktop). openbox pipe menu XML, `--list`는 탭 구분 목록.
  - `rootfs/usr/local/bin/raven-launcher`: xmonad용 메뉴. `raven-menu --list`를 rofi로 고른다.
  - `rootfs/usr/local/bin/raven-keys`: `/etc/raven/keys/$RAVEN_WM`(키<TAB>설명)을 rofi 목록으로 보여 준다. xmonad의 `Alt+Shift+/`와 메뉴의 `Keyboard Shortcuts`가 부른다. 목록 안 클릭은 줄을 고르기만 해서, 메뉴 항목을 더블클릭한 두 번째 클릭에 목록이 닫히지 않는다.
  - `raven-launcher`는 `/etc/raven/menu-keys/$RAVEN_WM`(메뉴 라벨<TAB>키)에 있는 항목의 키를 탭 뒤에 붙여 rofi `tab-stops`로 세로줄을 맞추고(공백으로 맞추지 않아 글꼴과 창 너비에 매이지 않는다), 실행 전에 TigerVNC 포인터의 버튼이 떼어질 때까지 기다린다(원격에서 늦게 오는 release가 새 창에 닿지 않게).
  - `rootfs/usr/local/bin/raven-panel`: tint2를 한 번만 띄운다. 창 관리자별 기본 설정에 addon 버튼(`/etc/raven/panel.d/*.tint2rc`)을 붙여 `/tmp/raven-tint2rc`로 띄운다.
  - `rootfs/usr/local/bin/raven-wallpaper`: 세션 홈의 `wallpaper.local.*`, 없거나 쓸 수 없으면 `wallpaper.*`로 배경을 칠한다. 이미지는 `xwallpaper --daemon`(크기 변경 시 다시 맞춤), 단색은 `xsetroot`.
  - `rootfs/usr/local/bin/raven-apply-addon`: 빌드 중 addon 하나를 적용.
  - `rootfs/usr/local/bin/raven-session-hooks`: addon이 둔 `/etc/raven/session.d/*`를 `start`(entrypoint, 창 관리자보다 먼저)와 `reload`(Raven이 홈 파일을 복사한 뒤)에 실행.
  - `rootfs/etc/raven/menu.d/00-core.conf`, `rootfs/etc/raven/menu.d/xmonad/00-core.conf`(창 관리자별 규칙), `rootfs/etc/raven/Xresources`, `rootfs/etc/xdg/openbox/menu.xml`.
  - `rootfs/etc/xdg/openbox/autostart`: openbox가 뜰 때 `raven-panel`을 부른다.
  - `rootfs/etc/xdg/tint2/tint2rc` (openbox), `rootfs/etc/raven/tint2/xmonad.tint2rc` (xmonad): 작업표시줄 기본 설정. tint2는 `-c`로 실행해서 세션 홈에 복사본을 만들지 않게 한다.
  - `rootfs/usr/local/bin/raven-usage`: 작업표시줄의 자원 사용량(tint2 executor, `execp_continuous`). 세션 자기 cgroup(`/sys/fs/cgroup`)의 `cpu.stat`, `memory.current`, 상한 파일을 5초마다 읽어 `raven ls`와 같은 단위로 한 줄씩 내고, 앞 줄과 같으면 내지 않는다(tint2는 실행기의 줄마다 패널 전체를 다시 배치한다). 고정 폭(monospace, 칸 채움)이라 숫자가 바뀌어도 작업표시줄이 움직이지 않는다.
- `xmonad/xmonad.hs`: xmonad 설정. mod는 Alt(Windows가 Win 키를 가로챔). EWMH와 docks로 tint2와 연동한다. `XMonad.Layout.Spacing`으로 창 사이와 화면 가장자리에 6px 간격(각 3px)을 두고 `Alt+g`로 끈다. 주 영역 창은 포커스가 없을 때 `logHook`(`markMaster`)이 주황색 테두리로 다시 칠한다.
- `raven-hostd`: 호스트 중계 (python3). abstract socket `@raven-host-<호스트 uid>`로 세션의 요청(세션 id + 라벨)을 받아 `raven run -t ID @LABEL`로 넘긴다. 요청한 프로세스의 cgroup에서 컨테이너를 찾아 label(`raven.user`, `raven.id`)이 그 사용자의 그 세션일 때만 받는다. 시작한 `raven`의 경로와 환경 변수를 물려받는다.
  - `rootfs/usr/local/bin/raven-host`: 세션 쪽 요청 프로그램 (python3). 실패하면 `xmessage`로 알린다.
- `addons/<name>/`: 기본 제공 addon. `edge`(기본으로 켜짐), `kime`(한글 입력기, upstream .deb를 버전과 sha256 고정. 기본 설정 `/etc/xdg/kime/config.yaml`은 두벌식과 Shift+Space 전환. VcXsrv가 한/영 키를 왼쪽 Alt로 보내서 작업표시줄 `한/A` 버튼이 `xdotool`로 Hangul 키를 보낸다), `files`(PCManFM. 공유 `~/Downloads`에 `.Trash-60000`이 생기지 않게 `post-install`이 휴지통을 끄고 삭제 확인은 유지한다. `/etc/xdg/mimeapps.list`로 디렉터리를 열고, `xdg-open`이 파일 종류를 알도록 `file`을 넣는다), `image-viewer`(Viewnior와 SVG·WebP loader. Edge의 .desktop도 PNG·JPEG·GIF·WebP를 가져가서 `/etc/xdg/mimeapps.list`에 그림의 기본 앱을 적는다. Ristretto는 `Delete`가 언제나 휴지통으로 보내서 쓰지 않는다).
- `docs/`: 사용자 매뉴얼.

## 규칙

- core와 `raven` CLI에 특정 앱 이름을 넣지 않는다. 앱별 설치, 설정, 런타임 요구사항은 addon에 둔다.
- 런타임 요구사항은 addon.conf → 이미지 label(`raven.seccomp`, `raven.shm-size`) → `run_container`로만 흐른다. 세션 환경 변수는 addon.conf `SESSION_ENV` → 이미지 `ENV`로만 넣는다.
- 홈 overlay(`~/.config/raven/home`)는 세션 사용자 권한의 `tar --no-overwrite-dir`로 푼다. 이미 있는 디렉터리의 권한과 시각을 바꾸지 않기 위해서다. `docker cp`는 묶음의 디렉터리 항목으로 기존 디렉터리의 권한과 시각을 덮어써서 쓰지 않는다 (세션의 `~/.config`가 775로 바뀐 적이 있다). 새 세션과 멈춘 세션은 시작 전에 볼륨으로 풀어서 세션 hook이 처음부터 그 파일을 보게 한다.
- 세션 메타데이터: 바뀌지 않는 값(id, display, port, cmd, geometry, user)은 container label, 바뀌는 값(이름)은 `~/.local/state/raven/<hostname>/`에 둔다.
- 세션 홈은 named volume에 둔다. 홈 디렉터리는 NFS다.
- 세션 백업(`raven backup`)은 켜진 세션을 홈을 읽는 동안 `docker pause`로 얼렸다가 이어 가고(뷰어는 끊지 않는다), 일시정지한 세션은 그대로 둔 채, 꺼진 세션은 그대로 묶는다. `--stop`은 껐다가 다시 켠다. 복원(`raven restore`)은 언제나 새 세션을 만든다. 묶기·검사·풀기는 `raven`에 들어 있는 python 도우미(`backup_helper`)가 세션 이미지의 `--rm --network none` 컨테이너에서 한다. 백업 파일은 NFS 홈의 0600 파일이라 컨테이너가 bind mount로 읽지 못하므로 표준 입력으로 넘긴다. `~/Downloads`는 넣지 않는다.
- 호스트에 패키지를 설치하지 않는다.
- 웹 파일 전송은 호스트 중계(`raven_web_host.py`의 `Files`)만 `~/Downloads`를 다룬다. 웹 컨테이너에 Downloads를 mount하지 않는다. 중계는 경로 구성 요소를 하나씩 `O_NOFOLLOW`로 연다. 세션이 Downloads에 아무 symlink나 만들 수 있고 중계는 호스트 사용자 권한이라, 따라가면 `~/.ssh` 같은 파일이 웹으로 나간다.
- `--no-sandbox`를 쓰지 않는다.
- Xvnc의 MIT-SHM은 끈 채로 둔다. 켜면 `run --host`로 띄운 Mesa 앱(wezterm 등)이 검은 창이 된다. `--ipc host`로 바꾸지 않는다.
- 세션과 호스트 사이에는 메뉴 라벨만 오간다. 호스트 명령은 호스트의 `~/.config/raven/menu.conf`에 있는 `LABEL = @COMMAND` 규칙에서만 찾고, 세션이 보낸 문자열을 명령으로 실행하지 않는다. 중계는 SO_PEERCRED의 pid로 요청한 프로세스의 컨테이너를 확인한다(세션 uid가 호스트 uid와 다르고 모든 사용자에게 같으므로 uid로는 가릴 수 없다).
- 세션 사용자는 고정 uid/gid 60000(`Dockerfile`, label `raven.uid`)이다. 빌드한 사람의 uid를 이미지에 넣지 않는다. `run_container`가 `--group-add <호스트 gid>`, `-e RAVEN_HOST_UID`를 주고 호스트 `~/Downloads`에 `g+rwxs`를 켠다. 다른 uid로 만들어진 홈 volume은 시작 전에 root 도우미 컨테이너로 소유자를 바꾼다.
- 세션 시간대는 `run_container`가 서버의 것(`TZ`, 없으면 `/etc/localtime`)을 `-e TZ`로 넘긴다. 이미지에는 시간대를 넣지 않는다.
- 앱의 기본 설정은 addon이 `/etc/xdg/<앱>`에 두고, 개인 설정(`~/.config/<앱>`, 홈 overlay)이 이긴다.
- 기본 앱은 addon의 `post-install`이 `/etc/xdg/mimeapps.list`의 `[Default Applications]`에 덧붙인다. 여러 addon이 같이 쓰는 파일이라 `rootfs/`로 두면 뒤에 쌓인 addon이 앞 addon의 기본 앱을 덮어쓴다. 이 파일에 다른 그룹을 만들지 않는다.
- 공유 `~/Downloads`를 다루는 앱은 휴지통을 쓰지 않게 한다. 휴지통은 호스트 `~/Downloads`에 세션 uid 소유의 0700 `.Trash-60000`을 만들어 호스트 사용자가 지울 수 없다.
- 일시정지한 세션(`docker pause`)에는 `docker exec`, `docker start`를 하지 않는다. `ensure_up`이 먼저 거절하고, 모든 세션을 도는 명령은 `running`만 다룬다. `pause`는 멈추기 전에 세션 안 X11 뷰어를 끝내고 `vncconfig -disconnect`로 웹 연결도 끊는다(멈춘 컨테이너의 뷰어 창은 사용자 X 서버에서 얼어붙는다).
- 세션의 메모리·CPU 상한은 컨테이너 HostConfig에만 둔다(label에 넣지 않는다). `raven limit`이 `docker update --memory X --memory-swap X --cpus Y`로 실행 중에 바꾸고, `recreate`는 이전 컨테이너의 값을 이어받는다. 메모리는 사용량 + 64MiB보다 작게 줄이지 않는다(cgroup v2는 그런 상한을 받고 바로 OOM kill한다). `limit`의 거절 종료 코드 3·4·5는 중계가 오류 code로 바꾸는 계약이다.
- 세션 안의 umask는 `002`다. entrypoint가 정하고, `docker exec`는 이를 물려받지 않으므로 사용자 명령을 실행하는 `run`, `shell`도 `umask 002`를 붙인다.
- 구형 X 서버(Xming 6.9, XInput 1.x) 지원을 유지한다.
- GHC는 빌드 단계에만 둔다. xmonad 실행 파일 이름은 `xmonad-x86_64-linux`로 둔다. 다른 이름이면 xmonad가 시작할 때마다 GHC로 다시 컴파일하려 한다. 재시작 키도 `restart "xmonad-x86_64-linux"`로 GHC 없이 재시작한다.
- 창 관리자 label(`raven.wm`)이 없는 세션은 openbox로 다룬다.
- 배경화면 설정은 이미지 label `raven.features`에 `wallpaper`가 있는 세션에만 복사한다(core `Dockerfile`이 붙이고 addon 이미지가 물려받는다). 이전 이미지 세션의 홈에는 파일을 쓰지 않는다.
- 배경화면 파일은 conf를 먼저 지우고, 이미지와 conf를 임시 파일을 거쳐 `mv`로 바꾼다. 중간에 끊겨도 conf와 다른 이미지가 짝지어지지 않고, 다음 복사 때 다시 한다. 세션 사본은 이미지 sha가 conf의 `sha=`와 다르면(동시에 쓴 경우) 다시 복사한다. 호스트 쪽에 잠금을 두지 않는 이유는 홈이 NFS여서 잠금에서 멈출 수 있기 때문이다.
- xwallpaper는 `--daemon --no-atoms`로 띄운다. Ubuntu 24.04의 0.7.3은 root pixmap atom을 갱신하다가, 이전 배경 pixmap이 없던 세션(새로 만들거나 재시작한 세션)에서 첫 크기 변경 때 자기 X 연결을 kill하고 죽는다(upstream 커밋 "Kill clients only once"에서 고침). 그러면 배경이 그때 크기에 멈춘다.
- `attach -g`는 모드를 만들어 출력에 건다. `xrandr --fb`로 바꾸지 않는다(아래 검증 항목과 같은 이유).
- CLI 명령이나 addon/메뉴 형식을 바꾸면 `docs/usage.md`와 관련 `docs/`를 같이 고친다. README는 기능 목록과 구조가 바뀔 때 고친다.
- 서버나 클라이언트에 필요한 것, Raven이 서버에 만들거나 바꾸는 것(파일, Docker 객체, 프로세스, 권한)이 바뀌면 `docs/install.md`를 고친다.
- xmonad 키를 바꾸면 `rootfs/etc/raven/keys/xmonad`(세션 안 목록), `rootfs/etc/raven/menu-keys/xmonad`(메뉴 항목 옆 키), `docs/usage.md`의 키 표를 같이 고친다.

## 검증

- 사용자의 X 서버에 창을 띄우지 않는다. 화면 확인은 세션 화면을 직접 캡처하거나, 다른 세션 화면에 attach해서 본다. 시험 셸에서는 먼저 `unset DISPLAY`를 하고, 인자 없는 `raven`(새 세션 + attach)을 실행하거나 `source`하지 않는다.
- 중계(`raven-hostd`)는 처음 띄운 `raven`의 경로와 `XDG_CONFIG_HOME`을 계속 쓴다. 시험용 설정이나 worktree로 시험한 뒤에는 `raven hostd stop`으로 내려 둔다.
- worktree에서 빌드할 때는 `RAVEN_IMAGE`, `RAVEN_CORE_IMAGE`로 다른 태그를 써서 main이 쓰는 `raven:latest`를 덮어쓰지 않는다.
- 화면 크기 변경은 `xrandr --fb`로 줄이지 않는다. 출력보다 작게 주면 실패하면서 VNC-0 출력이 꺼지고, 그 세션은 배경 등 출력 기반 동작이 깨진다. 실제와 같은 크기 변경은 다른 시험 세션 화면에 뷰어를 attach해서(RemoteResize) 만든다.
- 사용자의 `~/.config/raven`과 사용자가 만든 세션을 건드리지 않는다. 시험할 때는 `XDG_CONFIG_HOME`을 임시 디렉터리로 돌리고, 이름 붙인 시험 세션을 만든 뒤 `kill`한다. `raven menu sync`, `recreate -a`, `-t` 없는 `wallpaper set/color/clear`와 `home sync`는 모든 세션에 영향을 준다. 시험에서는 `-t 시험세션`만 쓴다. 시험용 설정으로 사용자 세션에 `attach`, `run`을 해도 그 설정의 메뉴, 배경, 홈 파일이 사용자 세션에 복사된다.
- 뷰어를 `timeout`으로 끝내도 세션 안의 `xtigervncviewer`는 남는다(`docker exec` 클라이언트만 끝남). 남은 뷰어는 RemoteResize로 화면 크기를 되돌리므로 크기 시험 전에 `docker exec <컨테이너> pkill -x xtigervncviewer`로 내린다.
- 순서:
  - `sh -n`으로 스크립트 문법 확인.
  - `raven build` → `raven addon ls`에서 BUILT 확인 → `docker image inspect`로 label 확인.
  - `raven new -d -s t xclock` → `raven menu show t` → `docker logs`에 `Zygote process exited`, `Fatal server error`가 없는지 확인 → `raven kill t`.
