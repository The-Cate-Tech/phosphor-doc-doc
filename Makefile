# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
#   make deps       what building needs, on Rocky/RHEL/Fedora (asks for your password)
#   make test       the test suite, in its own environment with the pinned engine
#   make dist       dist/phosphor-doc-doc-VERSION-vendored.tar
#   make rpm        the RPM, built with no network
#   make appimage   dist/Phosphor-Doc-Docs-x86_64.AppImage

VERSION := $(shell sed -n 's/^__version__ = "\(.*\)"/\1/p' src/phosphor_doc_doc/__init__.py)

.PHONY: deps vendor test dist rpm appimage

deps:
	sudo dnf install -y gcc git curl tar zstd binutils python3 python3-pip rpm-build rpmdevtools \
		desktop-file-utils libappstream-glib xcb-util-cursor

vendor:
	scripts/fetch-vendor.sh

test: vendor
	scripts/run-tests.sh

dist:
	scripts/make-dist.sh

rpm: dist
	mkdir -p build/rpm
	rpmbuild -tb --define "_topdir $(CURDIR)/build/rpm" dist/phosphor-doc-doc-$(VERSION)-vendored.tar
	cp build/rpm/RPMS/x86_64/*.rpm dist/

appimage:
	scripts/build-appimage.sh
