# xmonad is configured in Haskell; compile the config here so the image needs no GHC
FROM ubuntu:24.04 AS xmonad-build

RUN apt-get update \
 && apt-get install -y --no-install-recommends ghc libghc-xmonad-contrib-dev \
 && rm -rf /var/lib/apt/lists/*

COPY xmonad/xmonad.hs /src/xmonad.hs
# xmonad tries to recompile and re-exec itself unless the binary has this exact name
RUN cd /src && ghc --make -O2 -threaded -outputdir /tmp/ghc xmonad.hs -o /src/xmonad-x86_64-linux


# Ubuntu's tint2 with the patches in tint2/, as a package versioned <ubuntu version>+raven1
FROM ubuntu:24.04 AS tint2-build

ENV DEBIAN_FRONTEND=noninteractive
RUN sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/ubuntu.sources \
 && apt-get update \
 && apt-get install -y --no-install-recommends build-essential devscripts \
 && apt-get build-dep -y --no-install-recommends tint2

COPY tint2/ /patches/
WORKDIR /src
RUN apt-get source tint2 \
 && cd tint2-*/ \
 && mkdir -p debian/patches \
 && for p in /patches/*.patch; do cp "$p" debian/patches/ && basename "$p" >> debian/patches/series; done \
 && DEBFULLNAME=raven DEBEMAIL=raven@localhost dch --local +raven "Apply raven's tint2/ patches" \
 && DEB_BUILD_OPTIONS=nocheck dpkg-buildpackage -b -uc -us \
 && ls /src/tint2_*_amd64.deb


FROM ubuntu:24.04

# The session bus started by raven-entrypoint has a fixed address, so docker exec shells reach it too
ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    DBUS_SESSION_BUS_ADDRESS=unix:path=/tmp/raven-bus/bus

COPY --from=tint2-build /src/tint2_*_amd64.deb /tmp/
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl gpg fontconfig fonts-dejavu-core tzdata procps xauth \
      openbox tigervnc-standalone-server tigervnc-tools tigervnc-viewer \
      xtightvncviewer xinput x11-xserver-utils x11-apps x11-utils xterm /tmp/tint2_*_amd64.deb dbus-x11 dbus-daemon \
      python3-minimal rofi libxss1 xwallpaper \
 && rm /tmp/tint2_*_amd64.deb \
 && mkdir -p /usr/local/share/fonts/NotoSansKR \
 && curl -fsSL -o '/usr/local/share/fonts/NotoSansKR/NotoSansKR[wght].ttf' \
      'https://github.com/google/fonts/raw/main/ofl/notosanskr/NotoSansKR%5Bwght%5D.ttf' \
 && fc-cache -f \
 && rm -rf /var/lib/apt/lists/*

# The session user has its own uid, apart from every host account, so the image is the same
# whoever builds it. raven adds the host user's group to share ~/Downloads (see run_container).
RUN userdel -r ubuntu 2>/dev/null || true \
 && groupadd -g 60000 raven \
 && useradd -l -m -u 60000 -g 60000 -s /bin/bash raven \
 && mkdir -p /home/raven/Downloads \
 && chown -R raven:raven /home/raven

COPY --from=xmonad-build /src/xmonad-x86_64-linux /usr/local/bin/xmonad-x86_64-linux
# raven checks these: wallpaper support before writing wallpaper settings into a session,
# the session uid before giving an older home volume to that user
LABEL raven.features="wallpaper" raven.uid="60000"
COPY rootfs/ /

USER raven
WORKDIR /home/raven
ENTRYPOINT ["/usr/local/bin/raven-entrypoint"]
