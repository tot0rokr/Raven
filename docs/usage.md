# Raven 사용법

설치와 개요는 [README](../README.md), 메뉴 규칙은 [menu.md](./menu.md), addon 작성은 [addons.md](./addons.md).

## 접속 준비

서버와 클라이언트에 필요한 것, 설치, 제거는 [install.md](./install.md).

웹 접속은 [브라우저 접속](./web.md)을 따른다. `raven web init`으로 별도 단일 계정을 만들고 HTTPS에서 세션 생성·이름 변경·삭제·명령 실행과 화면 접속을 한다. 아래 준비는 X11 뷰어를 사용할 때만 필요하다.

- 클라이언트에 X 서버를 띄운다. Windows는 VcXsrv를 권장한다. Xming 6.9도 되지만 뷰어 창 크기가 고정된다 ([뷰어](#뷰어)).
- X11 forwarding을 켜고 서버에 접속한다.
  - OpenSSH: `ssh -Y user@server`. Windows OpenSSH는 먼저 `DISPLAY`를 정한다 (cmd: `set DISPLAY=127.0.0.1:0.0`, PowerShell: `$env:DISPLAY="127.0.0.1:0.0"`).
  - PuTTY: Connection > SSH > X11 > Enable X11 forwarding.
- 접속한 셸에서 `echo $DISPLAY`가 `localhost:10.0` 같은 값이면 된다. 비어 있으면 `new`와 `attach`가 `DISPLAY is not set`으로 멈춘다.
- tmux 안의 기존 셸은 이전 접속의 `DISPLAY`를 갖고 있다. 다시 접속한 뒤에는 새 창을 열거나 `eval "$(tmux show-environment -s DISPLAY)"`로 갱신한다.

## 명령 요약

| 명령                      | 하는 일                                                   |
| ------------------------- | --------------------------------------------------------- |
| `raven`, `raven new`      | 세션을 만들고 attach                                      |
| `raven attach`, `raven a` | 세션에 attach                                             |
| `raven ls`                | 세션 목록                                                 |
| `raven rename`            | 세션 이름 변경                                            |
| `raven run`               | 세션 화면에 앱 실행 (세션 안 또는 호스트)                 |
| `raven shell`             | 세션 안의 bash                                            |
| `raven pause`             | 세션의 앱을 메모리에 둔 채 멈춤                           |
| `raven resume`            | 일시정지한 세션을 이어감                                  |
| `raven kill`              | 세션과 홈 삭제                                            |
| `raven limit`             | 세션의 메모리·CPU 상한 확인과 실행 중 변경                |
| `raven backup`            | 세션 홈과 설정을 파일 하나로 백업                         |
| `raven restore`           | 백업 파일로 새 세션을 만듦                                |
| `raven recreate`          | 세션을 현재 이미지로 교체 (홈 유지)                       |
| `raven build`             | core 이미지와 켜진 addon으로 이미지 빌드                  |
| `raven addon`             | addon 목록, 켜기, 끄기, 만들기                            |
| `raven menu`              | 메뉴 규칙 편집, 반영, 확인                                |
| `raven home`              | 개인 설정 파일(`~/.config/raven/home`)을 세션 홈에 복사   |
| `raven hostd`             | 호스트 중계 상태, 시작, 중지                              |
| `raven web`               | HTTPS 웹 접속, 설정 저장, 상태 확인, 진단, 자동 기동, 인증서, 로그인 기기, 설정 백업, 비밀번호 변경 |
| `raven wallpaper`         | 배경화면 지정, 해제, 확인                                 |
| `raven doctor`            | 서버 준비 상태 점검 (아무것도 바꾸지 않음)                |
| `raven uninstall`         | 이 사용자의 세션, 홈, Raven 파일 제거                     |
| `raven help`              | 사용법 출력                                               |

## 세션

### 만들기

```bash
raven                                  # 새 세션(xmonad, xterm) 생성 후 attach
raven new -s web microsoft-edge        # 이름과 시작 명령 지정
raven new -w openbox -s ob             # 창 관리자를 openbox로
raven new -d -s sim xclock             # 만들기만 하고 attach하지 않음
raven -d -s sim xclock                 # 옵션으로 시작하면 new로 본다
```

| 옵션      | 의미                                              | 기본값                   |
| --------- | ------------------------------------------------- | ------------------------ |
| `-s NAME` | 세션 이름                                         | 없음                     |
| `-d`      | 만들기만 하고 attach하지 않는다                   | attach                   |
| `-g WxH`  | 가상 화면 크기                                    | `1600x900`               |
| `-w WM`   | 창 관리자 `xmonad` 또는 `openbox`                 | `xmonad` (`RAVEN_WM`)    |
| `CMD...`  | 시작 명령. 세션이 다시 뜰 때마다 다시 실행된다    | `xterm`                  |

- id는 0부터 비어 있는 가장 작은 번호다. 홈 volume이 남아 있는 번호도 건너뛴다.
- 이름은 영문자로 시작하고 영문자, 숫자, `_`, `.`, `-`만 쓴다. 세션끼리 겹칠 수 없다.
- 화면 번호는 `:100`부터, VNC 포트는 15900부터 비어 있는 것을 쓴다.

### TARGET

- 세션 id 또는 이름이다. 생략하면 가장 최근에 만들거나 `recreate`한 세션을 쓴다. `kill`과 `recreate`는 생략할 수 없다.
- `attach`, `shell`, `kill`, `recreate`, `rename`, `menu show`는 마지막 인자나 `-t TARGET`으로 받는다. `run`과 `wallpaper`는 `-t TARGET`만 받는다.
- 옵션은 TARGET 앞에 둔다 (`raven a -g 1920x1000 0`).

### attach와 detach

```bash
raven a web                            # 이름으로 attach
raven a -g 1920x1000 0                 # id로 attach, 가상 화면 크기 변경
raven a -d 0                           # 다른 뷰어를 끊고 attach
```

- 뷰어 창을 닫으면 detach다. 세션 안의 앱은 계속 실행된다.
- 한 세션에 뷰어 여러 개가 동시에 붙을 수 있다. `-d`는 나머지 X11 뷰어를 끊으며 브라우저 연결에는 적용하지 않는다.
- 꺼진 세션(`exited`)은 `attach`, `run`, `shell` 때 자동으로 켠다. 일시정지한 세션은 켜지 않고 거절한다([일시정지와 이어하기](#일시정지와-이어하기)).

### 목록과 이름

```bash
raven ls
raven rename 0 browser
```

```
ID   NAME             STATE    WM       DISPLAY  PORT   X11  WEB  CPU      MEM            CMD
0    browser          running  xmonad   :100     15900  1    1    3%/2     1.2GiB/4GiB    microsoft-edge
1    work             paused   xmonad   :101     15901  -    -    0%/2     842MiB/2GiB    xterm
2    ob               exited   openbox  :102     15902  -    -    -/2      -/2GiB         xterm
paused sessions keep their memory until resumed; a server reboot loses them
```

- `X11`은 붙어 있는 X11 뷰어 수, `WEB`은 브라우저(웹 게이트웨이) 연결 수다.
- `CPU`는 0.25초 동안 잰 사용률(코어 하나가 100%)과 코어 상한, `MEM`은 세션 컨테이너의 메모리 사용량과 상한이다([자원 상한](#자원-상한)). 막 이어간 세션은 잠깐 상한보다 높게 보일 수 있다. 상한이 없으면 `none`이다.
- 일시정지한 세션은 `X11`, `WEB`이 `-`이고 `MEM`은 그대로 남는다. 꺼진 세션은 네 칸 모두 `-`, 읽지 못한 값은 `?`다.
- 창 관리자를 고를 수 있기 전에 만든 세션은 `WM`이 openbox다.

### 앱 실행과 셸

```bash
raven run -t web xclock                # 세션 안(컨테이너)에서 실행
raven run -t web 'xterm -e top'        # sh -c로 실행하므로 셸 문법을 쓸 수 있다
raven run -t 0 --host gtkwave a.vcd    # 호스트 앱을 세션 화면에 실행
raven run -t 0 @Terminal               # menu.conf의 호스트 항목을 라벨로 실행
raven shell -t 0                       # 세션 안의 bash (DISPLAY 설정됨)
```

- `run`은 앱을 띄우고 바로 돌아온다.
- `--host`(`-H`)와 `@LABEL`은 [호스트 앱](#호스트-앱).
- 세션마다 D-Bus 세션 버스가 하나 있다(`unix:path=/tmp/raven-bus/bus`). 세션 안의 앱과 `run`, `shell`로 연 셸이 같은 버스를 쓴다. `--host`로 띄운 호스트 앱은 호스트의 버스를 쓴다.

### 재시작과 보존

세션 컨테이너는 `--restart unless-stopped`로 실행된다. VM이 재부팅되면 다시 뜨고, 시작 명령(`new`의 CMD)도 다시 실행된다. 열려 있던 다른 창은 다시 뜨지 않는다.

- 세션마다 메모리·CPU 상한이 있고 process/thread는 512개까지다. swap은 쓰지 않는다. 메모리 상한을 넘는 앱은 커널이 종료할 수 있으므로 미저장 작업이 유지된다고 보장하지 않는다. 상한은 [자원 상한](#자원-상한)에서 정하고 바꾼다.
- 상한은 컨테이너의 앱에 적용된다. `--host` 앱과 호스트 중계에는 적용되지 않는다.

### 자원 상한

```bash
raven new -m 4g -c 3 -s big xterm      # 만들 때 정한다 (기본 2g, 2코어)
raven limit big                        # 지금 상한과 사용량
raven limit big -m 6g -c 4             # 실행 중에 바로 바꾼다. 앱은 그대로다
raven limit big -m 25% -c 50%          # 서버 전체의 몫으로
raven limit big -m max -c max          # 서버 전체 (100%와 같다)
raven limit                            # 모든 세션의 상한·사용량과 메모리 상한 합계
```

- 메모리 `SIZE`는 `512m`, `1.5g`, `4g`처럼 단위(k, m, g)를 붙이고, CPU는 코어 수(`0.5`, `2.5`)다. `N%`(1–100)는 서버 메모리(`/proc/meminfo`)나 코어 수(`nproc`)의 몫, `max`는 서버 전체다. 비율과 `max`는 그때의 서버 값으로 계산해 숫자로 저장한다.
- 범위: 메모리 512MiB–서버 전체, CPU 0.5–서버 코어 수(소수 둘째 자리까지). 비율로 계산한 값이 최솟값보다 작으면 거절한다.
- `limit`의 변경은 `docker update`로 하므로 세션을 다시 시작하지 않는다. 바꾼 값은 컨테이너에 저장되어 재시작·재부팅 뒤에도 남고, `recreate`도 이어받는다. `restore`와 `new`는 `-m`, `-c`가 없으면 기본값을 쓴다.
- 한 번 건 상한을 "제한 없음"으로 되돌리지는 않는다. Docker의 `update`가 실행 중인 컨테이너의 메모리·CPU 상한을 지우지 못하기 때문이다(`0`은 무시되고 메모리의 `-1`은 거부된다. 이를 고치려던 [moby PR #34133](https://github.com/moby/moby/pull/34133)은 병합되지 않았다). 서버 전체를 쓰게 하려면 `max`를 건다. 서버의 메모리나 코어를 늘린 뒤에는 `max`를 다시 걸어야 늘어난 만큼 쓴다.
- 메모리를 지금 사용량 + 64MiB보다 작게 줄이는 것은 거절한다. 리눅스는 그런 상한을 받아들인 뒤 바로 앱을 종료하기 때문이다. 일시정지한 세션은 늘리기만 된다. 꺼진 세션은 범위 안이면 아무 값이나 된다.
- 출력은 상한이 서버의 몇 %인지 함께 보인다(`3GiB (9.6% of 31.3GiB)`, 서버 전체면 `(max)`). 모든 세션의 메모리 상한 합이 서버 메모리를 넘으면 `raven limit`이 경고한다. 그 자체로 막지는 않지만, 세션들이 한꺼번에 상한까지 쓰면 커널이 앱을 종료한다.
- 기본값은 환경 변수 `RAVEN_MEMORY`, `RAVEN_CPUS`로 바꾼다(같은 형식, 비율·`max` 가능).
- 거절할 때 종료 코드: 3(값·범위), 4(사용량보다 작은 메모리), 5(일시정지 중 줄이기).
- 웹 화면의 세션 카드 `자원`도 같은 일을 한다([화면 사용](./web.md#화면-사용)).
- 세션 안에서는 작업표시줄에서 사용량과 상한을 본다([작업표시줄](#작업표시줄)).

| 데이터                                  | 재시작 (재부팅) | `recreate` | `kill` |
| --------------------------------------- | --------------- | ---------- | ------ |
| 세션 홈 `/home/raven` (앱 설정, 프로필) | 유지            | 유지       | 삭제   |
| 홈 밖의 파일 (컨테이너 파일시스템)      | 유지            | 삭제       | 삭제   |
| `~/Downloads` (호스트 디렉터리)         | 유지            | 유지       | 유지   |
| 세션 이름, 시작 명령, 화면 번호, 포트   | 유지            | 유지       | 삭제   |

재부팅 뒤 추가로 띄울 앱은 세션 홈에 적는다 (`raven shell`로 편집). 둘 다 `app &` 형식의 셸 스크립트다.

- xmonad 세션: `~/.config/raven/autostart`
- openbox 세션: `~/.config/openbox/autostart`

### 일시정지와 이어하기

```bash
raven pause work      # 앱을 멈춘 자리에 그대로 둔다
raven resume work     # 멈춘 자리에서 이어간다
raven attach work
```

- 일시정지는 세션 컨테이너의 프로세스를 멈춘 그대로 메모리에 둔다(`docker pause`). 열린 창, 저장하지 않은 입력, 계산 중이던 상태가 그대로 남고 CPU는 쓰지 않는다. 이어하면 같은 프로세스가 멈춘 곳에서 계속한다.
- 메모리(RAM)는 계속 차지한다. 서버가 재부팅되면 일시정지 상태는 사라지고 세션은 [재시작과 보존](#재시작과-보존)처럼 새로 뜬다.
- 멈추기 전에 이 세션의 뷰어를 모두 끊는다(X11 뷰어 창이 닫히고 브라우저 화면은 끊긴다). 이어한 뒤 다시 `attach`한다.
- 멈춘 동안 `attach`, `run`, `shell`, `menu show`, `home sync -t`, `wallpaper -t`는 `raven resume`을 하라고 하고 거절한다. 모든 세션에 적용하는 `menu sync`, `home sync`, `wallpaper`는 멈춘 세션을 건너뛰고, `recreate -a`는 건너뛴 세션을 알린다. `kill`과 `recreate -t`는 멈춘 세션에도 한다(앱 상태는 사라진다).
- `run --host`로 띄운 호스트 앱은 컨테이너 밖에 있어서 같이 멈추지 않는다. 세션 앱의 네트워크 상대편(원격 서버 등)이 연결을 끊는 것은 막지 못한다.
- 미리 열어 둔 `raven shell`도 멈췄다가 이어하면 계속된다. `~/Downloads`는 호스트 폴더라서 멈춘 동안에도 웹의 `파일`로 주고받을 수 있다.
- 앱 메모리를 버리고 새로 시작하려면 일시정지가 아니라 `raven recreate -t TARGET`을 쓴다.

### 백업과 복원

```bash
raven backup sim                    # 켜진 세션은 잠깐 얼려서 백업한다(앱은 그대로 이어진다)
raven backup sim --stop             # 앱을 끝내고 백업한 뒤 다시 켠다
raven backup sim -o ~/sim.tar       # 저장할 곳을 정한다
raven restore ~/.local/share/raven/backups/session-0-sim-20261119T020938Z.tar
raven restore sim.tar -s sim2 -g 1920x1080     # 이름·해상도를 바꿔 복원
```

- 백업은 세션 홈(`/home/raven` 전체, 권한·소유자·symlink 포함)과 세션 설정(이름, 시작 명령, 창 관리자, 해상도, 만든 이미지)을 파일 하나(`.tar`)에 담는다. 기본 저장 위치는 `~/.local/share/raven/backups/`(`XDG_DATA_HOME`을 따름)이고, 디렉터리는 `0700`, 파일은 `0600`이다. 파일은 암호화하지 않으므로 서버 밖으로 옮길 때는 직접 보호한다.
- `~/Downloads`는 세션 홈이 아니라 모든 세션이 같이 쓰는 호스트 폴더라서 들어가지 않는다. 필요하면 따로 백업한다. 소켓·FIFO·장치 파일은 빼고 개수를 알린다.
- 앱이 파일을 쓰는 중에 읽으면 백업이 어긋나므로, 켜진 세션은 홈을 읽는 동안 얼린다(`docker pause`). 끝나면 바로 이어 가므로 앱과 창은 닫히지 않고, 화면과 뷰어는 그동안 멈췄다가 그대로 이어진다. 이 백업은 그 순간 전원이 나간 상태와 같다: 파일은 그 시점으로 맞지만 앱이 메모리에만 들고 있던 저장하지 않은 내용은 없다.
- 일시정지한 세션은 그대로 백업하고 일시정지한 채로 둔다. 꺼진 세션은 그대로 백업하고 꺼진 채로 둔다.
- `--stop`은 세션을 끄고(앱이 끝나고 저장하지 않은 작업은 사라진다) 백업한 뒤 다시 켠다(시작 명령이 새로 실행된다). 앱이 끝날 때 저장까지 마친 상태를 남기고 싶을 때 쓴다.
- 백업한 파일 경로는 표준 출력으로, 나머지 안내는 표준 오류로 나온다.
- `restore`는 언제나 새 세션(새 번호, 새 홈 volume)을 만들고 기존 세션을 덮어쓰지 않는다. 만든 뒤 attach하지 않고 `raven attach N`을 알려 준다. 이름·창 관리자·해상도·시작 명령은 백업의 값을 쓰고 `-s`, `-w`, `-g`, 뒤의 CMD로 바꾼다. 백업의 이름을 다른 세션이 쓰고 있으면 `-s`로 다른 이름을 준다.
- 복원 전에 파일 형식, 내용의 sha256, 각 항목의 경로(홈 밖을 가리키는 `../`·절대 경로, symlink 아래의 항목 금지)와 종류(장치·FIFO 금지)를 확인한다. 하나라도 틀리면 아무것도 만들지 않는다. 다른 사용자의 백업이거나 지금과 다른 이미지로 만든 백업이면 경고만 하고 지금 이미지로 만든다. 세션 사용자(60000)가 아닌 소유자의 파일은 60000으로 바꾼다.
- 복원한 세션에도 `new`처럼 메뉴, 배경화면, [개인 설정 파일](#개인-설정-파일)이 적용된다. 같은 경로의 개인 설정 파일이 복원한 파일을 덮는다.

### 지우기

```bash
raven kill sim
```

컨테이너, 홈 volume, 세션 이름, 호스트 앱 로그를 지운다. 되돌릴 수 없다. `~/Downloads`는 호스트 디렉터리라 남는다. 지우기 전에 남겨 둘 파일이 있으면 [`raven backup`](#백업과-복원)으로 백업한다.

## 창 관리자

세션마다 `raven new -w xmonad|openbox`로 고른다. 기본은 xmonad이고 `RAVEN_WM` 환경 변수로 바꾼다. `recreate`해도 유지된다.

### xmonad

타일링 창 관리자다. 새 창이 화면을 나눠 갖고, 대화상자와 오류 창은 가운데에 떠 있는 창으로 뜬다. 설정(`xmonad/xmonad.hs`)은 이미지 빌드 단계에서 컴파일되어 들어가므로, 바꾸려면 파일을 고치고 `raven build` 후 새 세션을 만들거나 `recreate`한다.

Windows가 Win 키를 가로채므로 조작 키(mod)는 Alt다.

| 키                                      | 동작                                              |
| --------------------------------------- | ------------------------------------------------- |
| `Alt+p`                                 | 메뉴 (rofi, 작업표시줄의 `menu` 버튼과 같음)      |
| `Alt+Shift+Enter`                       | 메뉴의 `Terminal` 항목 (기본 xterm)               |
| `Alt+j` / `Alt+k`                       | 다음 / 이전 창으로 포커스                         |
| `Alt+Shift+j` / `Alt+Shift+k`           | 포커스된 창을 다음 / 이전 자리와 바꿈             |
| `Alt+Enter`                             | 포커스된 창을 주 영역으로                         |
| `Alt+m`                                 | 주 영역 창으로 포커스                             |
| `Alt+h` / `Alt+l`                       | 주 영역 줄이기 / 늘리기                           |
| `Alt+,` / `Alt+.`                       | 주 영역 창 수 늘리기 / 줄이기                     |
| `Alt+\`, `Alt+Space`                    | 레이아웃 전환 (좌우 분할, 상하 분할, 전체 화면)   |
| `Alt+Shift+\`, `Alt+Shift+Space`        | 레이아웃 초기화 (주 영역, 간격도 처음대로)        |
| `Alt+n`                                 | 창 크기를 레이아웃에 다시 맞춤                    |
| `Alt+1`..`9`                            | 작업 공간 이동                                    |
| `Alt+Shift+1`..`9`                      | 포커스된 창을 작업 공간으로 보냄                  |
| `Alt+t`                                 | 떠 있는 창을 다시 타일로                          |
| `Alt+왼쪽 드래그` / `Alt+오른쪽 드래그` | 창을 띄워서 이동 / 크기 조절                      |
| `Alt+Shift+c`                           | 포커스된 창 닫기                                  |
| `Alt+g`                                 | 창 사이 간격 끄기 / 켜기                          |
| `Alt+q`                                 | xmonad 재시작 (창은 유지)                         |
| `Alt+Shift+/`                           | 이 단축키 목록 (메뉴의 `Keyboard Shortcuts`)      |

- 포커스된 창은 파란 테두리, 주 영역(좌우 분할의 왼쪽, 상하 분할의 위쪽) 창은 포커스가 없을 때 주황색 테두리다. 창이 하나면 테두리가 없다.
- 세션 안에서 `Alt+Shift+/`나 메뉴의 `Keyboard Shortcuts`로 이 표를 rofi 목록으로 본다. 목록은 이미지의 `/etc/raven/keys/xmonad`다. 바깥을 클릭하거나 Esc로 닫는다. 목록 안의 클릭은 줄을 고르기만 한다.
- 메뉴(`Alt+p`)에서 단축키가 있는 항목은 라벨 뒤 같은 세로줄에 키를 보인다(`Terminal`, `Keyboard Shortcuts`). 항목과 키의 짝은 이미지의 `/etc/raven/menu-keys/xmonad`(라벨<TAB>키)에 있다. 항목은 더블클릭(더블탭)이나 Enter로 실행한다. 두 번 누르는 간격이 0.2초쯤을 넘으면 항목을 고르기만 한다.
- `Alt+Tab`은 Windows가 가로챈다. 창 이동은 `Alt+j`/`Alt+k`를 쓴다. `Alt+Space`, `Alt+Shift+Space`는 Windows가 창 메뉴 키로 가로챌 수 있어서(Windows 뷰어, 브라우저 모두) 레이아웃 전환과 초기화는 `Alt+\`, `Alt+Shift+\`를 쓴다.
- `Alt+Shift+Enter`가 띄우는 터미널은 `menu.conf`의 `Terminal` 항목으로 바꾼다. 예: `Terminal = @wezterm --config 'front_end="WebGpu"' start --always-new-process` (호스트 wezterm). 메뉴의 Terminal도 같이 바뀐다.
- 창 사이와 화면 가장자리에 6px 간격을 둔다. 창이 하나여도 둔다. 배경화면은 이 간격과 빈 작업 공간에서 보인다. `Alt+g`로 끄면 창이 화면을 빈틈없이 채운다. 세션이 다시 뜨면 켜진 상태로 돌아간다.

### openbox

바탕화면 우클릭 메뉴와 창 제목 표시줄이 있는 일반 데스크톱이다. 작업표시줄 버튼으로 최소화와 복원을 한다.

## 메뉴

xmonad 세션은 `Alt+p`나 작업표시줄의 `menu` 버튼, openbox 세션은 바탕화면 우클릭으로 연다. 메뉴는 열 때마다 규칙 파일과 설치된 앱의 `.desktop` 파일로 새로 만들어진다.

```bash
raven menu edit                        # ~/.config/raven/menu.conf 편집 후 실행 중인 모든 세션에 반영
raven menu sync                        # 편집기 없이 고친 경우 수동 반영
raven menu show -t 0                   # 세션 0의 실제 메뉴를 "LABEL<TAB>COMMAND"로 출력
```

```
# ~/.config/raven/menu.conf
Edge (work) = microsoft-edge --profile-directory=Work
Terminal = @wezterm --config 'front_end="WebGpu"' start --always-new-process
!Microsoft Edge
```

- 편집기는 `$VISUAL`, `$EDITOR`, `vi` 순서로 고른다. vim이나 nvim이면 `--clean`으로 연다.
- 세션을 다룰 때(`new`, `attach`, `run`, `shell`, `recreate`)도 호스트의 `menu.conf`를 세션에 복사한다.
- 규칙 문법, 우선순위, 세션별 항목은 [menu.md](./menu.md).

## 작업표시줄

세션 화면 아래쪽에 [tint2](https://gitlab.com/o9000/tint2) 작업표시줄이 있다. 오른쪽은 세션의 자원 사용량, 날짜와 시각이다.

- xmonad 세션: 왼쪽부터 `menu` 버튼, 작업 공간별 창 목록이다. 현재 작업 공간이 강조된다. 창 버튼을 누르면 그 창으로 이동하고, 가운데 버튼은 창을 닫는다. 기본 설정은 이미지의 `/etc/raven/tint2/xmonad.tint2rc`.
- openbox 세션: 열린 창 목록이고, 창 버튼을 누르면 최소화와 복원이 바뀐다. 기본 설정은 이미지의 `/etc/xdg/tint2/tint2rc`.
- 자원 사용량 `CPU 12%/2  MEM 342MiB/2GiB`는 CPU 사용량(한 코어 = 100%)/상한 코어 수, 메모리 사용량/상한이다. `raven ls`, `raven limit`과 같은 값이고, 상한이 없으면 `none`이다. 5초마다 세션의 cgroup에서 읽으므로 `raven limit`이나 웹의 `자원`으로 바꾼 상한이 다음 갱신에 보인다([자원 상한](#자원-상한)). 값이 그대로면 다시 그리지 않는다. 메모리 사용량에는 커널이 비울 수 있는 파일 캐시도 들어간다.
- addon이 넣은 버튼은 시계 앞에 붙는다. 예: `kime` addon의 `한/A` 버튼 ([한글 입력](#한글-입력)).
- 최대화하거나 타일로 배치한 창은 작업표시줄 위까지만 차지한다.
- 세션 홈에 `~/.config/tint2/tint2rc`가 있으면 창 관리자와 상관없이 그 파일을 쓴다. `raven shell`에서 위 기본 설정을 복사한 뒤 고친다. 설정 항목은 [tint2 매뉴얼](https://gitlab.com/o9000/tint2/-/blob/master/doc/tint2.md).
- 설정을 바꾼 뒤에는 `raven shell`에서 `pkill -x tint2; sleep 1; setsid raven-panel >/dev/null 2>&1 &`로 다시 띄운다.

## 호스트 앱

호스트에 설치된 GUI 앱을 세션 화면에 띄운다.

```bash
raven run -t web --host gtkwave wave.vcd                      # 명령을 직접 지정
raven run -t web @Terminal                                    # menu.conf의 호스트 항목 라벨로
raven run -t web @"Host shell"                                # 라벨에 공백이 있을 때
```

- 호스트 프로세스라 격리되지 않는다. 호스트의 홈, 설정, 셸 환경을 그대로 쓴다.
- SSH가 끊겨도 세션 화면에 남는다. 세션을 `kill`하거나 `recreate`하면 화면이 사라지면서 함께 종료된다.
- 출력과 오류는 `$XDG_RUNTIME_DIR/raven-<uid>/<id>.log`에 쌓인다.

### 메뉴의 호스트 항목

`raven menu edit`으로 `menu.conf`를 열고 명령 앞에 `@`를 붙인 항목을 적는다.

```
Terminal = @wezterm --config 'front_end="WebGpu"' start --always-new-process
```

- 세션 메뉴에서 누르면 호스트에서 실행된다. 명령줄에서는 `raven run -t TARGET @Terminal`.
- 메뉴 항목은 컨테이너 안에서 실행되므로 호스트 중계 `raven-hostd`에 요청을 보낸다. 세션은 라벨만 보내고, 명령은 호스트의 `~/.config/raven/menu.conf`에서만 찾는다. 요청한 프로세스가 그 사용자의 그 세션 컨테이너 안에 있을 때만 받는다(프로세스의 cgroup으로 컨테이너를 찾고 label을 확인한다).
- 그래서 `@` 항목은 사용자의 `menu.conf`에서만 동작한다. 이미지 기본 규칙이나 addon의 `menu.conf`에 넣으면 메뉴에는 나오지만 누르면 오류 창이 뜬다.
- 호스트 항목 기능 이전 이미지로 만든 세션에서는 메뉴에서 실행되지 않는다. `raven recreate`로 옮긴다. 명령줄의 `raven run @LABEL`은 이미지와 상관없이 된다.

### 호스트 중계

```bash
raven hostd                            # 상태 (pid, 로그 위치)
raven hostd start
raven hostd stop
```

- 세션을 다루는 명령(`new`, `attach`, `run`, `shell`, `recreate`)이 실행될 때 중계가 없으면 띄운다. VM 재부팅 뒤 메뉴에서 호스트 앱이 안 뜨면 `raven hostd start`를 실행한다.
- 중계는 처음 띄운 `raven`의 경로와 환경 변수(`XDG_CONFIG_HOME` 등)를 계속 쓴다.
- 로그는 `$XDG_RUNTIME_DIR/raven-<uid>/hostd.log`.

### wezterm

- 호스트의 `~/.wezterm.lua`를 그대로 쓴다. GPU 없이 Mesa llvmpipe로 그리므로 호스트에 `libegl1`, `libegl-mesa0`이 있어야 한다.
- `--always-new-process`: 다른 화면에서 실행 중인 wezterm 프로세스에 새 창이 붙어 엉뚱한 화면에 뜨는 것을 막는다.
- `--config 'front_end="WebGpu"'`를 붙인다. 기본 렌더러(OpenGL)와 `Software`는 세션 화면이 커질 때(뷰어 창을 키울 때) 처음 뜰 때의 높이 아래를 그리지 않는다. 폭은 따라간다. 줄어드는 것은 문제없다. WebGpu는 키우고 줄여도 창 전체를 그린다(wezterm 20240203, Mesa 25.2 llvmpipe에서 확인).
  ```
  Terminal = @wezterm --config 'front_end="WebGpu"' start --always-new-process
  ```

## 배경화면

```bash
raven wallpaper set ~/Pictures/bg.jpg               # 모든 세션 (채우기 방식 zoom)
raven wallpaper set -m maximize ~/Pictures/bg.png   # 채우기 방식 지정
raven wallpaper set -t web ~/Pictures/b2.jpg        # 이 세션만
raven wallpaper color -t web '#24303c'              # 단색 (세션 구분용)
raven wallpaper clear [-t TARGET]                   # 해제
raven wallpaper                                     # 현재 설정 보기
```

- 이미지는 PNG와 JPEG만 받는다.
- 채우기 방식(`-m`)은 xwallpaper의 것을 쓴다: `zoom`(꽉 채우고 넘치는 부분 자름), `maximize`(비율 유지, 전체가 보이게), `center`, `tile`, `stretch`, `focus`.
- `-t` 없이 지정하면 모든 세션에 적용된다. 호스트의 `~/.config/raven/wallpaper.conf`, `wallpaper.img`에 저장되고, 실행 중인 세션에는 바로, 멈춘 세션에는 다음에 다룰 때 복사된다.
- `-t`로 지정하면 그 세션 홈에만 저장되고(`wallpaper.local.*`) 전체 배경보다 우선한다. `clear -t`로 지우면 전체 배경으로 돌아간다. 세션 홈에 있으므로 `recreate`해도 유지된다. 멈춘 세션에 `-t`를 주면 그 세션을 켠다.
- `raven wallpaper`는 전체 설정과, 실행 중인 세션 중 자기 설정이 있는 세션만 보여 준다. 세션 설정의 형식이 잘못됐으면 `(invalid)`로 보이고 전체 배경이 대신 칠해진다.
- 세션에 복사하지 못하면 `wallpaper not updated` 경고만 내고 attach, run은 그대로 진행한다. 복사는 다음에 그 세션을 다룰 때 다시 한다.
- 뷰어 창 크기에 맞춰 화면 크기가 바뀌면 배경을 다시 맞춘다(`xwallpaper --daemon`).
- 배경화면 기능 이전 이미지로 만든 세션에는 복사하지 않는다. `raven recreate` 뒤부터 적용된다.

## 개인 설정 파일

호스트의 `~/.config/raven/home/`은 세션 홈(`/home/raven`)과 같은 구조다. 여기 둔 파일은 모든 세션 홈의 같은 경로로 복사된다. 설정은 사람마다 각자의 호스트 `~/.config/raven/`에 있으므로, 같은 VM을 쓰는 사람끼리 섞이지 않는다.

```bash
mkdir -p ~/.config/raven/home/.config
ln -s ~/dotfiles/.config/kime ~/.config/raven/home/.config/kime   # dotfiles의 설정을 연결
raven home sync                        # 실행 중인 모든 세션에 바로 반영
raven home sync -t web                 # 이 세션만
```

- 세션을 다룰 때(`new`, `attach`, `run`, `shell`, `recreate`) 바뀐 것이 있으면 복사한다. 새 세션과 멈춘 세션은 시작하기 전에 복사하므로, 세션 안의 데몬(kime 등)이 처음부터 이 설정을 쓴다.
- 실행 중인 세션에 복사하면 addon의 세션 hook이 바뀐 설정을 다시 읽는다 ([addons.md](./addons.md#세션-hook)).
- symlink는 호스트에서 따라가서, 가리키는 내용을 복사한다. dotfiles 저장소를 가리키게 두면 된다.
- 호스트가 기준이다. 여기 있는 경로는 세션 쪽 사본을 덮어쓴다. 여기 없는 세션 파일은 건드리지 않고, 이미 있는 디렉터리의 권한도 바꾸지 않는다. 여기서 파일을 지워도 세션의 사본은 남는다.
- 바뀌었는지는 묶음의 sha256으로 판단한다. 기록은 `~/.local/state/raven/<hostname>/<id>.home`. 작은 설정 파일용이다. 큰 파일을 두면 세션을 다룰 때마다 묶는 시간이 든다.
- 세션 하나만 다르게 하려면 `raven shell`로 그 세션 홈에서 고친다. 이 디렉터리에 있는 경로는 다음 복사 때 덮어써진다.

## 한글 입력

`kime` addon을 켜면 세션 안에서 kime로 한글을 입력한다. Windows IME가 조합한 글자는 VcXsrv를 거쳐 세션으로 넘어오지 않으므로, 한글 조합은 세션 안의 입력기가 한다.

```bash
raven addon enable kime
raven build
raven recreate web                     # 기존 세션은 recreate, 새 세션은 바로 적용
```

- 기본 설정은 addon이 이미지의 `/etc/xdg/kime/config.yaml`에 둔 것이다. 두벌식이고, Shift+Space와 kime 기본 전환 키(한/영, 오른쪽 Alt, `Super+Space`, `Muhenkan`)로 바꾼다. `Esc`는 영문으로 돌린다.
- 내 설정은 `~/.config/raven/home/.config/kime/config.yaml`에 둔다 ([개인 설정 파일](#개인-설정-파일)). 세션 홈에 `~/.config/kime/config.yaml`이 있으면 기본 설정 대신 그 파일 전체를 쓴다. 다른 자판(예: 신세벌식 P2)을 쓰려면 기본 설정을 복사해서 `hangul.layout`을 바꾼다. 개인 설정에도 Shift+Space 같은 전환 키를 넣어야 키보드로 바꿀 수 있다.
- GTK3 앱(Edge 포함)은 GTK 입력 모듈로, xterm 같은 X 앱은 XIM으로 kime에 붙는다. 환경 변수 `GTK_IM_MODULE`, `QT_IM_MODULE`, `XMODIFIERS`는 addon이 이미지에 넣는다.
- kime 설정이 바뀌어 복사되면 kime가 다시 뜬다. 이미 열린 xterm 같은 XIM 앱은 다시 열어야 한글이 된다.
- VcXsrv는 Windows 한국어 자판의 한/영 키와 한자 키를 왼쪽 Alt(`Alt_L`)와 왼쪽 Ctrl(`Control_L`)로 보낸다. 한국어 자판은 오른쪽 Alt와 오른쪽 Ctrl을 `VK_HANGUL`, `VK_HANJA`로 바꾸는데, VcXsrv의 키 변환표(`hw/xwin/winkeybd.h`)에는 이 두 키가 없어서 오른쪽 표시(확장 비트)가 빠진다. 그래서 세션에서는 한/영 키를 왼쪽 Alt와 구별할 수 없고, kime 설정의 `AltR`, `Hangul` 전환이 동작하지 않는다.
- 키보드 전환 키는 VcXsrv를 거쳐도 그대로 오는 조합이어야 한다. 기본 설정의 Shift+Space가 그렇다. kime는 Shift의 좌우를 구별하지 않는다. 개인 설정에서는 이렇게 쓴다.
  ```yaml
  # ~/.config/raven/home/.config/kime/config.yaml (engine.global_hotkeys 아래)
  S-Space:
    behavior: !Toggle
    - Hangul
    - Latin
    result: Consume
  ```
- 작업표시줄의 `한/A` 버튼을 누르면 포커스된 창의 한/영이 바뀐다. 버튼은 그 창에 `Hangul` 키를 보내므로 kime 설정의 `global_hotkeys`에 `Hangul` 전환이 있어야 한다(kime 기본 설정에 있다).
- xmonad는 마우스가 올라간 창에 포커스를 준다. 버튼으로 가는 길에 다른 창 위를 지나면 그 창이 바뀐다.
- 한/영 상태는 창(입력 칸)마다 따로다. kime의 `global_category_state: true`도 지금은 효과가 없다. 창이 포커스를 받을 때마다 kime가 그 창의 상태로 공유 상태를 덮어쓴다(kime 소스의 XIM `handle_set_focus`, GTK3 `focus_in`).
- 키가 X에 어떤 키로 오는지는 세션 xterm에서 `xev -event keyboard | grep --line-buffered -A2 KeyPress`를 실행하고, 뜬 창에서 그 키를 눌러 본다.
- Windows 쪽 IME는 영문 상태로 둔다. 한글 상태면 Windows IME가 키를 먼저 가로챌 수 있다.
- 세션에 D-Bus가 있어 kime의 상태 표시(indicator)도 뜨지만, 작업표시줄(tint2)은 이 방식의 트레이(StatusNotifierItem)를 보여 주지 못해서 화면에는 나오지 않는다. Wayland 모듈은 세션에서 뜨지 않는다. 둘 다 XIM과 GTK 입력에는 영향이 없다.
- 로그는 세션 안의 `/tmp/kime.err`(kime가 직접 쓴다). kime가 시작하지 못한 경우의 출력은 `/tmp/raven-kime.log`.

## 파일 주고받기

- 세션의 `~/Downloads`는 호스트 `~/Downloads`를 그대로 연결한 것이다. 모든 세션이 같은 디렉터리를 쓴다. Edge로 받은 파일도 여기 생긴다.
- 세션 사용자는 호스트 계정과 다른 uid 60000이다. 대신 호스트 사용자의 기본 그룹을 함께 받는다. Raven은 세션을 만들 때 호스트 `~/Downloads`에 그룹 쓰기와 setgid를 켠다(`chmod g+rwxs`). 그래서 세션이 만든 파일은 호스트에서 소유자 `60000`, 그룹은 호스트 사용자 그룹, 권한 `rw-rw-r--`로 보이고, 호스트 사용자가 고치고 지울 수 있다.
- 세션 안의 umask는 `002`다(시작 명령, 메뉴 앱, `raven run`, `raven shell`). 앱이 권한을 따로 정해 만든 파일은 그 권한을 따른다.
- 기본 그룹을 다른 사람과 같이 쓰는 계정이면(사용자별 개인 그룹이 아니면) 그 그룹 사람들도 `~/Downloads`에 쓸 수 있게 된다.
- 이전부터 `~/Downloads`에 있던 하위 디렉터리는 그룹 쓰기가 없으면 세션에서 그 안에 쓸 수 없다. 필요하면 호스트에서 `chmod g+ws`.
- PC와 주고받을 때는 웹 화면의 `파일`로 이 폴더에 올리고 내려받는다([브라우저 접속](./web.md#화면-사용)).
- 그 밖의 세션 파일은 `docker cp`로 꺼낸다. 컨테이너 이름은 `raven-<user>-<id>`다.

### 파일 관리자

`files` addon(PCManFM)을 켜면 세션 안에서 파일을 찾아 열고 관리한다.

```bash
raven addon enable files
raven build                  # 새 세션부터 들어간다. 기존 세션은 raven recreate로 바꾼다(앱이 종료된다)
```

- 메뉴의 `Files`는 홈, `Downloads`는 공유 `~/Downloads`를 연다. 왼쪽 Places에 Home Folder와 Downloads가 있다.
- 다른 앱이 `xdg-open`으로 폴더를 열 때도 이 파일 관리자가 열린다.
- 폴더 만들기(Ctrl+Shift+N), 이름 바꾸기(F2), 복사·잘라내기·붙여넣기, 열기를 지원한다. 한글과 공백이 든 이름도 그대로 다룬다.
- 삭제(Delete)는 확인 창을 거쳐 바로 지운다. 휴지통은 쓰지 않는다. 공유 `~/Downloads`에서 휴지통을 쓰면 호스트 쪽에 세션 uid 소유의 `.Trash-60000`이 생겨 호스트 사용자가 지울 수 없기 때문이다.
- 만든 파일과 폴더의 권한은 위의 umask와 setgid 규칙을 따라 호스트 사용자가 고치고 지울 수 있다.
- 텍스트 편집기는 들어 있지 않다. 웹 문서와 PDF는 Edge로 열린다. 그림은 [이미지 뷰어](#이미지-뷰어)를 켜면 Viewnior로 열린다(켜지 않으면 PNG, JPEG, GIF, WebP는 Edge로). 그 밖의 파일은 `Open With`에서 앱을 고른다.
- 개인 설정은 홈 overlay의 `~/.config/libfm/libfm.conf`, `~/.config/pcmanfm/`이 이긴다. Places의 Downloads는 처음 시작할 때 `~/.config/gtk-3.0/bookmarks`가 없으면 만든다.

```bash
docker cp raven-$USER-0:/home/raven/.config/raven/autostart .
```

### 이미지 뷰어

`image-viewer` addon(Viewnior)을 켜면 세션 안에서 그림을 본다.

```bash
raven addon enable image-viewer
raven build                  # 새 세션부터 들어간다. 기존 세션은 raven recreate로 바꾼다(앱이 종료된다)
```

- PNG, JPEG, GIF, BMP, TIFF, SVG, WebP를 연다. 파일 관리자에서 그림을 열거나 다른 앱이 `xdg-open`으로 그림을 열면 Viewnior가 뜬다.
- 명령줄에서는 `raven run -t TARGET 'viewnior /home/raven/Downloads/그림.png'`. 메뉴의 `Viewnior`는 빈 창으로 연다.
- 같은 폴더의 그림을 이름순으로 넘긴다. `→`, `Space`는 다음, `←`, `BackSpace`는 이전이다. `Esc`나 `q`로 닫는다.
- 삭제(`Delete`)는 확인 창을 거쳐 바로 지운다. 휴지통은 쓰지 않는다([파일 관리자](#파일-관리자)와 같은 이유). 확인 창은 `Cancel`에 포커스가 있다.
- Edge도 PNG, JPEG, GIF, WebP를 연다고 알리므로, addon이 `/etc/xdg/mimeapps.list`에 Viewnior를 그림의 기본 앱으로 적는다. 홈 overlay의 `~/.config/mimeapps.list`가 이 설정을 이긴다.
- 개인 설정은 `~/.config/viewnior/viewnior.conf`다. 처음 실행할 때 만든다.

## 앱 추가 (addon)

```bash
raven addon ls                         # NAME, ENABLED, BUILT(현재 이미지에 포함), SOURCE, DESCRIPTION
raven addon new gtkwave gtkwave        # apt 패키지만 쓰는 addon 생성
raven addon enable gtkwave             # 켜기 (disable로 끄기)
raven build                            # 이미지 재빌드
raven recreate -a                      # 모든 세션을 새 이미지로 교체 (홈 유지)
```

- 기본 제공 addon은 `~/raven/addons/`, 사용자 addon은 `~/.config/raven/addons/`에 둔다. 이름이 같으면 사용자 addon이 우선한다.
- 켜진 목록은 `~/.config/raven/addons.enabled`다. 파일이 없으면 `edge`만 켜진 것으로 본다.
- 저장소 등록, 설정 파일, 실행 옵션 고정 등 작성법은 [addons.md](./addons.md).

## 이미지 갱신

```bash
raven build                            # core + 켜진 addon으로 raven:latest 빌드
raven build --no-cache                 # Edge 등 패키지까지 새로 받기
raven recreate web                     # 세션 하나를 새 이미지로
raven recreate -a                      # 모든 세션을 새 이미지로
```

- 이미지를 다시 빌드해도 실행 중인 세션은 이전 이미지를 계속 쓴다. `recreate`로 옮긴다.
- `recreate`는 컨테이너만 교체하고 홈 volume, 이름, 시작 명령, 화면 번호, 포트, 창 관리자는 유지한다. 세션 안의 앱은 다시 시작된다.
- 세션 사용자 uid는 이미지 label `raven.uid`(60000)에 있다. 이전 이미지는 빌드한 사람의 uid를 썼다. 다른 uid로 만들어진 홈 volume은 컨테이너를 만들 때(`new`, `recreate`) 이 uid로 소유자를 바꾼다.
- `build`의 인자는 `docker build`에 그대로 넘긴다. `--pull`은 core의 base 이미지에만 적용된다.

## 뷰어

`attach`는 클라이언트 X 서버의 XInput 버전을 확인해 뷰어를 고른다.

| X 서버    | XInput | 뷰어              | 창 크기                             |
| --------- | ------ | ----------------- | ----------------------------------- |
| VcXsrv    | 2.x    | `xtigervncviewer` | 뷰어 창 크기에 가상 화면이 따라간다 |
| Xming 6.9 | 1.x    | `xtightvncviewer` | 고정. `-g WxH`로 지정               |

- `xtigervncviewer`는 XInput 2가 없으면 `X Input 2 (or newer) is not available`로 끝난다. 그래서 XInput 1.x 서버에는 `xtightvncviewer`를 쓴다.
- `-g WxH`는 attach 전에 세션 화면 크기를 바꾼다. `xtigervncviewer`는 그 뒤에도 창 크기를 따라간다.
- `xtigervncviewer` 안에서 `F8`을 누르면 뷰어 메뉴가 열린다 (전체 화면, 종료 등).
- 클립보드: `xtigervncviewer`의 클립보드 옵션(`SendClipboard`, `AcceptClipboard`)은 기본으로 켜져 있다. Windows까지 이어지는지는 X 서버의 클립보드 설정에 달렸고, 아직 확인하지 않았다.

## 환경 변수

| 변수               | 의미                                       | 기본값                       |
| ------------------ | ------------------------------------------ | ---------------------------- |
| `RAVEN_WM`         | `new`의 기본 창 관리자                     | `xmonad`                     |
| `RAVEN_MEMORY`     | `new`·`restore`의 기본 메모리 상한          | `2g`                         |
| `RAVEN_CPUS`       | `new`·`restore`의 기본 CPU 상한             | `2`                          |
| `RAVEN_IMAGE`      | 세션 이미지                                | `raven:latest`               |
| `RAVEN_CORE_IMAGE` | core 이미지                                | `raven-core:latest`          |
| `XDG_CONFIG_HOME`  | 설정 디렉터리 (`$XDG_CONFIG_HOME/raven`)   | `~/.config`                  |
| `XDG_STATE_HOME`   | 세션 이름 디렉터리                         | `~/.local/state`             |
| `XDG_RUNTIME_DIR`  | 호스트 앱 인증, 로그, 중계 로그            | 없으면 `/tmp`                |
| `VISUAL`, `EDITOR` | `menu edit`의 편집기                       | `vi`                         |
| `TZ`               | 세션 시간대 (세션을 만들 때 넘긴다)        | 서버의 `/etc/localtime`      |

개발 중인 worktree를 기존 이미지와 나란히 시험할 때는 이미지 이름을 바꾼다.

```bash
RAVEN_IMAGE=raven:dev RAVEN_CORE_IMAGE=raven-core:dev ./raven build
RAVEN_IMAGE=raven:dev RAVEN_CORE_IMAGE=raven-core:dev ./raven new -s dev
```

## 데이터 위치

| 데이터                 | 위치                                                  |
| ---------------------- | ----------------------------------------------------- |
| 세션 홈 (앱 설정 전체) | Docker volume `raven-<user>-home-<id>`                |
| 다운로드               | 호스트 `~/Downloads` (모든 세션이 공유)               |
| 세션 이름              | `~/.local/state/raven/<hostname>/<id>.name`           |
| 개인 설정 파일         | `~/.config/raven/home/` (세션 홈과 같은 구조)         |
| 개인 설정 복사 기록    | `~/.local/state/raven/<hostname>/<id>.home`           |
| addon 설정             | `~/.config/raven/addons.enabled`, `addons/<name>/`    |
| 메뉴 규칙              | `~/.config/raven/menu.conf`                           |
| 전체 배경화면          | `~/.config/raven/wallpaper.conf`, `wallpaper.img`     |
| 세션별 배경화면        | 세션 홈의 `~/.config/raven/wallpaper.local.*`         |
| `run --host` 인증/로그 | `$XDG_RUNTIME_DIR/raven-<uid>/<id>.xauth`, `<id>.log` |
| 호스트 중계 로그       | `$XDG_RUNTIME_DIR/raven-<uid>/hostd.log`              |

- 홈이 NFS라서 세션 홈은 로컬 디스크의 volume에 둔다. Chromium 계열 프로필의 SQLite 잠금 문제를 피하기 위해서다.
- 세션 이름은 호스트별 디렉터리에 둔다. NFS 홈을 공유하는 다른 호스트와 섞이지 않게 하기 위해서다.
- Raven이 서버에 만들고 바꾸는 것 전체(Docker 이미지, 컨테이너, volume, 중계 프로세스, `~/Downloads` 권한)와 제거 방법은 [install.md](./install.md#raven이-만들고-바꾸는-것).

## 문제 해결

- 먼저 `raven doctor`로 서버 준비 상태를 본다([install.md](./install.md#첫-실행-확인)).
- `DISPLAY is not set`: X11 forwarding 없이 접속했다. [접속 준비](#접속-준비)를 본다.
- `image raven:latest not found`: `raven build`를 먼저 실행한다.
- `session N did not come up`: `docker logs raven-<user>-N`으로 Xvnc 오류를 확인한다.
- 메뉴의 호스트 항목을 눌렀더니 오류 창이 뜬다: `raven hostd`로 중계가 떠 있는지 보고, 없으면 `raven hostd start`. 라벨이 호스트 `menu.conf`에 `LABEL = @COMMAND`로 있는지 확인한다. `permission denied`면 중계가 세션 uid 분리 이전 버전이다. `raven hostd stop` 뒤 다시 띄운다. `RAVEN_HOST_UID is not set`이면 세션을 `raven recreate`한다.
- 호스트 wezterm 창이 검게 나온다: MIT-SHM을 끄기 전에 만든 세션이다. `raven recreate`로 옮긴다.
- addon을 켰는데 세션에 앱이 없다: `raven addon ls`에서 `BUILT`를 확인하고 `raven recreate`로 새 이미지로 옮긴다.
- Edge가 `Zygote process exited`로 죽는다: 이미지 label `raven.seccomp`가 비어 있다. `edge` addon을 켜고 빌드했는지 확인한다.
- 화면 크기를 바꾼 뒤 배경이 처음 바꾼 크기에 멈춰 있다(반복되거나 잘려 보인다): xwallpaper 0.7.3이 첫 크기 변경 때 죽는 문제다. 고치기 전 이미지의 세션이면 `raven recreate`.
- 배경화면이 안 보인다: 배경화면 기능 이전 이미지의 세션이면 `raven recreate`. xmonad 세션은 창 사이 6px 간격과 빈 작업 공간에서 보인다. 간격 기능 이전 이미지의 xmonad 세션은 창이 화면을 덮는다.
- `Alt+Tab`이 세션으로 가지 않는다: Windows가 가로챈다. xmonad에서는 `Alt+j`/`Alt+k`를 쓴다.
- 한글이 입력되지 않는다: `raven addon ls`에서 kime가 `BUILT`인지, 세션이 그 이미지로 `recreate`됐는지 확인한다. 세션 안에서 `pgrep -a kime`로 데몬을 보고, 한/영 키는 [한글 입력](#한글-입력)을 본다.
- `home files not updated`: `~/.config/raven/home` 안의 symlink가 없는 곳을 가리키거나 읽을 수 없는 파일이 있다. 고친 뒤 `raven home sync -t TARGET`.
