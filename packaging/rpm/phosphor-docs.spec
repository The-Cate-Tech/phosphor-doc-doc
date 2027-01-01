# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# RPM for RHEL 10 / Rocky 10 / AlmaLinux 10 and Fedora. The reference build is Rocky 10:
#   scripts/make-dist.sh
#   rpmbuild -ta dist/phosphor-docs-VERSION-vendored.tar
# Builds with no network: everything it needs is in the vendored tarball.
#
# One package carries its own Python, Qt and LibreOffice engine (docs/DECISIONS.md D32), so the
# same file installs on EL 10 and Fedora and needs no extra repository on either.

# Prebuilt official binaries inside: nothing to strip, split into debuginfo or rewrite.
%global debug_package %{nil}
%global _build_id_links none
%global __os_install_post %{nil}
# The bundled libraries are private: never offer them to other packages, and list what is really
# needed from the system by hand below (worked out with ldd; scripts/check-libs.sh).
%global __provides_exclude_from ^%{_libdir}/%{name}/.*$
%global __requires_exclude_from ^%{_libdir}/%{name}/.*$
# The package was phosphor-doc-doc until 0.1.2 (docs/DECISIONS.md D65). The menu entry and the icon
# keep that file name, so a pinned icon and "open with" choices made under the old name still work.
%global firstname phosphor-doc-doc
# The name of the computer a package was built on is nobody's business.
%global _buildhost localhost

Name:           phosphor-docs
Version:        0.1.3
Release:        1%{?dist}
Summary:        Word processor with a clean dark look, powered by LibreOffice's engine
# Phosphor Docs is GPL-3.0-or-later. The rest are the bundled parts; every text is in the package.
License:        GPL-3.0-or-later AND MPL-2.0 AND LGPL-3.0-only AND Python-2.0.1 AND BSD-3-Clause AND MIT AND Unicode-3.0 AND OFL-1.1 AND Zlib AND FTL AND IJG AND Apache-2.0
URL:            https://github.com/The-Cate-Tech/phosphor-docs
Source0:        %{url}/releases/download/v%{version}/%{name}-%{version}-vendored.tar

ExclusiveArch:  x86_64

BuildRequires:  gcc
BuildRequires:  binutils
BuildRequires:  python3
BuildRequires:  desktop-file-utils
BuildRequires:  libappstream-glib
# System libraries, by soname so the same list holds on EL 10 and Fedora. GTK, GStreamer and
# Java appear in engine plug-ins that Phosphor Docs never loads, so they are not asked for.
Requires:       libEGL.so.1()(64bit)
Requires:       libGL.so.1()(64bit)
Requires:       libICE.so.6()(64bit)
Requires:       libSM.so.6()(64bit)
Requires:       libX11-xcb.so.1()(64bit)
Requires:       libX11.so.6()(64bit)
Requires:       libXext.so.6()(64bit)
Requires:       libXinerama.so.1()(64bit)
Requires:       libXrandr.so.2()(64bit)
Requires:       libXrender.so.1()(64bit)
Requires:       libcairo.so.2()(64bit)
Requires:       libcups.so.2()(64bit)
Requires:       libdbus-1.so.3()(64bit)
Requires:       libfontconfig.so.1()(64bit)
Requires:       libfreetype.so.6()(64bit)
Requires:       libnspr4.so()(64bit)
Requires:       libnss3.so()(64bit)
Requires:       libnssutil3.so()(64bit)
Requires:       libplc4.so()(64bit)
Requires:       libplds4.so()(64bit)
Requires:       libsmime3.so()(64bit)
Requires:       libssl3.so()(64bit)
Requires:       libwayland-client.so.0()(64bit)
Requires:       libwayland-cursor.so.0()(64bit)
Requires:       libwayland-egl.so.1()(64bit)
Requires:       libxcb-cursor.so.0()(64bit)
Requires:       libxcb-icccm.so.4()(64bit)
Requires:       libxcb-image.so.0()(64bit)
Requires:       libxcb-keysyms.so.1()(64bit)
Requires:       libxcb-randr.so.0()(64bit)
Requires:       libxcb-render-util.so.0()(64bit)
Requires:       libxcb-shape.so.0()(64bit)
Requires:       libxcb-xkb.so.1()(64bit)
Requires:       libxkbcommon-x11.so.0()(64bit)
Requires:       libxkbcommon.so.0()(64bit)
Requires:       libavahi-client.so.3()(64bit)
Requires:       libavahi-common.so.3()(64bit)
Requires:       libgcc_s.so.1()(64bit)
Requires:       libgio-2.0.so.0()(64bit)
Requires:       libglib-2.0.so.0()(64bit)
Requires:       libgmodule-2.0.so.0()(64bit)
Requires:       libgobject-2.0.so.0()(64bit)
Requires:       libgssapi_krb5.so.2()(64bit)
Requires:       libgthread-2.0.so.0()(64bit)
Requires:       libstdc++.so.6()(64bit)
Requires:       libxcb-glx.so.0()(64bit)
Requires:       libxcb-render.so.0()(64bit)
Requires:       libxcb-shm.so.0()(64bit)
Requires:       libxcb-sync.so.1()(64bit)
Requires:       libxcb-util.so.1()(64bit)
Requires:       libxcb-xfixes.so.0()(64bit)
Requires:       libxcb.so.1()(64bit)
Requires:       libz.so.1()(64bit)
Requires:       libzstd.so.1()(64bit)
BuildRequires:  libEGL.so.1()(64bit)
BuildRequires:  libGL.so.1()(64bit)
BuildRequires:  libICE.so.6()(64bit)
BuildRequires:  libSM.so.6()(64bit)
BuildRequires:  libX11-xcb.so.1()(64bit)
BuildRequires:  libX11.so.6()(64bit)
BuildRequires:  libXext.so.6()(64bit)
BuildRequires:  libXinerama.so.1()(64bit)
BuildRequires:  libXrandr.so.2()(64bit)
BuildRequires:  libXrender.so.1()(64bit)
BuildRequires:  libcairo.so.2()(64bit)
BuildRequires:  libcups.so.2()(64bit)
BuildRequires:  libdbus-1.so.3()(64bit)
BuildRequires:  libfontconfig.so.1()(64bit)
BuildRequires:  libfreetype.so.6()(64bit)
BuildRequires:  libnspr4.so()(64bit)
BuildRequires:  libnss3.so()(64bit)
BuildRequires:  libnssutil3.so()(64bit)
BuildRequires:  libplc4.so()(64bit)
BuildRequires:  libplds4.so()(64bit)
BuildRequires:  libsmime3.so()(64bit)
BuildRequires:  libssl3.so()(64bit)
BuildRequires:  libwayland-client.so.0()(64bit)
BuildRequires:  libwayland-cursor.so.0()(64bit)
BuildRequires:  libwayland-egl.so.1()(64bit)
BuildRequires:  libxcb-cursor.so.0()(64bit)
BuildRequires:  libxcb-icccm.so.4()(64bit)
BuildRequires:  libxcb-image.so.0()(64bit)
BuildRequires:  libxcb-keysyms.so.1()(64bit)
BuildRequires:  libxcb-randr.so.0()(64bit)
BuildRequires:  libxcb-render-util.so.0()(64bit)
BuildRequires:  libxcb-shape.so.0()(64bit)
BuildRequires:  libxcb-xkb.so.1()(64bit)
BuildRequires:  libxkbcommon-x11.so.0()(64bit)
BuildRequires:  libxkbcommon.so.0()(64bit)
BuildRequires:  libavahi-client.so.3()(64bit)
BuildRequires:  libavahi-common.so.3()(64bit)
BuildRequires:  libgcc_s.so.1()(64bit)
BuildRequires:  libgio-2.0.so.0()(64bit)
BuildRequires:  libglib-2.0.so.0()(64bit)
BuildRequires:  libgmodule-2.0.so.0()(64bit)
BuildRequires:  libgobject-2.0.so.0()(64bit)
BuildRequires:  libgssapi_krb5.so.2()(64bit)
BuildRequires:  libgthread-2.0.so.0()(64bit)
BuildRequires:  libstdc++.so.6()(64bit)
BuildRequires:  libxcb-glx.so.0()(64bit)
BuildRequires:  libxcb-render.so.0()(64bit)
BuildRequires:  libxcb-shm.so.0()(64bit)
BuildRequires:  libxcb-sync.so.1()(64bit)
BuildRequires:  libxcb-util.so.1()(64bit)
BuildRequires:  libxcb-xfixes.so.0()(64bit)
BuildRequires:  libxcb.so.1()(64bit)
BuildRequires:  libz.so.1()(64bit)
BuildRequires:  libzstd.so.1()(64bit)
Requires:       hicolor-icon-theme
# lp and lpstat, for printing. Not required: everything else works without a printer.
Recommends:     cups-client

# dnf and the software apps put this package in place of the old one by themselves, and
# `dnf install phosphor-doc-doc` still finds it.
Provides:       %{firstname} = %{version}-%{release}
Obsoletes:      %{firstname} < 0.1.3

Provides:       bundled(libreoffice) = 26.2.7
Provides:       bundled(python3) = 3.12.16
Provides:       bundled(qt6-qtbase) = 6.12.1
Provides:       bundled(pdfium) = 161.0.8216

%description
Phosphor Docs is a word processor that opens like any traditional one, in a dark look that
is easy on the eyes. It opens and saves OpenDocument, Word (.docx and .doc), Rich Text and plain
text, exports PDF, and prints what the preview shows. RHEL 10 and its rebuilds ship no office suite, so this package brings its
own LibreOffice engine, official and unmodified, private to this program.

No telemetry and no account. It looks for updates only when you ask it to.

Until version 0.1.2 this program was called Phosphor Doc-Docs (package phosphor-doc-doc).

%prep
%autosetup

%build
scripts/build-bundle.sh "$PWD/bundle"

%install
mkdir -p %{buildroot}%{_libdir} %{buildroot}%{_bindir} %{buildroot}%{_datadir}/icons
cp -a bundle %{buildroot}%{_libdir}/%{name}
ln -s ../%{_lib}/%{name}/bin/%{name} %{buildroot}%{_bindir}/%{name}
# The command's first name goes on working: Phosphor Calculator and Phosphor Notes start it by that name.
ln -s %{name} %{buildroot}%{_bindir}/%{firstname}
install -Dm644 data/%{firstname}.desktop %{buildroot}%{_datadir}/applications/%{firstname}.desktop
install -Dm644 data/io.github.the_cate_tech.PhosphorDocDoc.metainfo.xml \
    %{buildroot}%{_metainfodir}/io.github.the_cate_tech.PhosphorDocDoc.metainfo.xml
cp -r data/icons/hicolor %{buildroot}%{_datadir}/icons/

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/%{firstname}.desktop
appstream-util validate-relax --nonet %{buildroot}%{_metainfodir}/*.metainfo.xml
%{buildroot}%{_libdir}/%{name}/bin/%{name} --selftest

%files
%license LICENSE THIRD-PARTY.md TRADEMARKS.md
%doc README.md CHANGELOG.md docs/PRIVACY.md docs/FORK.md docs/LICENSING.md
%{_bindir}/%{name}
%{_bindir}/%{firstname}
%{_libdir}/%{name}/
%{_datadir}/applications/%{firstname}.desktop
%{_metainfodir}/io.github.the_cate_tech.PhosphorDocDoc.metainfo.xml
%{_datadir}/icons/hicolor/*/apps/%{firstname}.*

%changelog
* Fri Jan 01 2027 Dennis Godowsky - 0.1.3-1
- The program is now called Phosphor Docs, and the package phosphor-docs. It takes the place
  of phosphor-doc-doc on upgrade; settings, recent files and the old command stay.
- The package no longer names the computer that built it

* Wed Dec 30 2026 Dennis Godowsky - 0.1.2-1
- Bug pass: charts are kept and saved; no key ends the program; damaged files are refused
  instead of freezing; one file, one window; emoji and input methods; the Spelling window
- New: Open Recent, several documents, footnotes, columns, Check for Updates through the system

* Tue Dec 22 2026 Dennis Godowsky - 0.1.1-1
- The font box is a drop-down; new documents start at 12 points

* Tue Dec 22 2026 Dennis Godowsky - 0.1.0-1
- Everyday word processing: dialogs, find and replace, printing, tables, pictures, safety copies

* Tue Dec 22 2026 Dennis Godowsky - 0.0.3-1
- First package
