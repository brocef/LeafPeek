"""Fetching the items' icons and keeping them (leafpeek/host/item_icons.py; the item-icons item's criteria 7 to 13). A small server on
this computer stands in for OSMS, and the test moves the clock."""

from __future__ import annotations

import logging
import os
import re
import socket
import threading
import zlib

import cv2
import numpy as np
import pytest

from icon_server import SAFETY, HandClock, icon_server, move, picture, png, settled
from leafpeek.host import item_icons
from leafpeek.host.item_icons import BadPicture, Clock, ItemIcons, decoded, written_again
from leafpeek.tables import items

KNOWN = sorted(i for item in items.table() for i in item.ids if 2_000_000 <= i < 3_000_000)[:60]
RED = 2000000
DAY = 24 * 3600


@pytest.fixture
def server():
    with icon_server() as made:
        yield made


@pytest.fixture
def make(server, tmp_path):
    """Makes `ItemIcons` that ask the test's server, with a clock of their own, and closes them after the test."""
    made = []

    def one(folder=tmp_path / "item-icons", **given) -> ItemIcons:
        made.append(ItemIcons(folder, **{"address": server.address, "clock": HandClock()} | given))
        return made[-1]

    yield one
    server.gate.set()
    for icons in made:
        icons.close()


def block(kind: bytes, content: bytes) -> bytes:
    return len(content).to_bytes(4, "big") + kind + content + zlib.crc32(kind + content).to_bytes(4, "big")


def built(rows: bytes, across=2, down=2, depth=8, colour=6, interlaced=0, before=b"", after=b"", packed=None) -> bytes:
    """A PNG file made by hand, from its rows as PNG has them (each begins with its filter)."""
    head = across.to_bytes(4, "big") + down.to_bytes(4, "big") + bytes([depth, colour, 0, 0, interlaced])
    data = zlib.compress(rows) if packed is None else packed
    return item_icons.SIGNATURE + block(b"IHDR", head) + before + block(b"IDAT", data) + after + block(b"IEND", b"")


ROWS = (b"\0" + b"\x10\x20\x30\xff" * 2) * 2  # 2 x 2 pixels of one colour


# ------------------------------------------------------------------------------------------------------- the picture's check


def test_a_good_picture_keeps_what_can_be_seen_and_nothing_else():
    text = block(b"tEXt", b"Comment\0MARKER-TEXT") + block(b"iCCP", b"MARKER-PROFILE") + block(b"acTL", b"MARKER-MOVES") + block(b"eXIf", b"MARKER-EXIF")
    hidden = b"\0" + b"\x01\x02\x03\x00" + b"\x10\x20\x30\x80"  # a colour nobody can see, and a half see-through pixel
    got = written_again(built(hidden * 2, before=text, after=block(b"tIME", b"MARKER-TIME")))
    assert decoded(got).tolist() == [[[0, 0, 0, 0], [0x30, 0x20, 0x10, 0x80]]] * 2
    assert b"MARKER" not in got and written_again(got) == got  # the kept file gives the same file, so the same version


def test_a_picture_without_opacity_and_one_with_a_see_through_colour():
    rows = (b"\0" + b"\x10\x20\x30" + b"\x40\x50\x60") * 2
    assert decoded(written_again(built(rows, colour=2)))[0].tolist() == [[0x30, 0x20, 0x10, 255], [0x60, 0x50, 0x40, 255]]
    clear = block(b"tRNS", b"\0\x40\0\x50\0\x60")
    assert decoded(written_again(built(rows, colour=2, before=clear)))[0].tolist() == [[0x30, 0x20, 0x10, 255], [0, 0, 0, 0]]


def _one_byte_wrong(data: bytes) -> bytes:
    middle = data.index(b"IDAT") + 8
    return data[:middle] + bytes([data[middle] ^ 1]) + data[middle + 1:]


BAD = {
    "empty": b"", "text": b"<html>not a picture</html>", "only the first bytes": item_icons.SIGNATURE, "cut short": png(picture())[:-20],
    "without its last block": png(picture())[:-12], "one byte wrong": _one_byte_wrong(png(picture())), "129 wide": png(picture(across=129)),
    "a wrong check sum": png(picture())[:-1] + b"x", "4 bits": built(ROWS, depth=4), "129 high": png(picture(down=129)), "no width": built(b"", across=0), "16 bits": png(picture().astype(np.uint16) * 257),
    "no colours": png(picture()[..., 0]), "a palette": built(b"\0\0\0" * 2, colour=3, before=block(b"PLTE", b"\1\2\3")),
    "interlaced": built(ROWS, interlaced=1), "fewer rows than it says": built(ROWS[:9]), "more rows than it says": built(ROWS + ROWS),
    "something after it": png(picture()) + b"x", "an unknown needed part": built(ROWS, before=block(b"NEED", b"")),
    "two heads": built(ROWS, before=block(b"IHDR", b"\0\0\0\2\0\0\0\2\10\6\0\0\0")), "no such filter": built(b"\5" + ROWS[1:]),
    "not packed as PNG packs": built(ROWS, packed=b"nothing packed"), "packed data cut short": built(ROWS, packed=zlib.compress(ROWS)[:-3]),
    "unpacks to 50 MB": built(b"", packed=zlib.compress(b"\0" * 50_000_000)),
    "too large": built(ROWS, before=block(b"tEXt", b"x" * item_icons.MOST)),
}


@pytest.mark.parametrize("data", BAD.values(), ids=BAD.keys())
def test_a_bad_file_is_refused(data):
    with pytest.raises(BadPicture):
        written_again(data)


def test_a_file_that_unpacks_to_much_more_is_not_unpacked(monkeypatch):
    longest = []
    real = zlib.decompressobj

    class Watched:
        def __init__(self):
            self.real = real()

        def decompress(self, data, most):
            longest.append(most)
            return self.real.decompress(data, most)

        eof = property(lambda self: self.real.eof)
        unused_data = property(lambda self: self.real.unused_data)

    monkeypatch.setattr(zlib, "decompressobj", Watched)
    with pytest.raises(BadPicture):
        written_again(BAD["unpacks to 50 MB"])
    assert longest == [2 * 9 + 1]


# ------------------------------------------------------------------------------------------------------- the address


def test_the_address_is_osms_s_and_no_other():
    assert item_icons.ADDRESS.format(RED) == "https://osmsdataexplorer.com/data/current/images/items/02000000.png"
    assert ItemIcons("anywhere")._address == item_icons.ADDRESS


def test_an_icon_is_fetched_kept_and_given_out(make, server, tmp_path):
    icons = make()
    assert icons.versions([RED]) == {}
    icons.want([RED])
    settled(icons)
    version = icons.versions([RED, KNOWN[5]])[str(RED)]
    assert re.fullmatch("[0-9a-f]{8}", version) and icons.versions([KNOWN[5]]) == {}
    file = icons.png(RED, version)
    assert (tmp_path / "item-icons" / f"{RED}.png").read_bytes() == file and [p.name for p in (tmp_path / "item-icons").iterdir()] == [f"{RED}.png"]
    assert np.array_equal(decoded(file), decoded(png(picture(RED)))) and np.array_equal(icons.pixels(RED), decoded(file))
    assert not icons.pixels(RED).flags.writeable and icons.pixels(RED) is icons.pixels(RED)
    assert icons.png(RED, "00000000") is None and icons.png(KNOWN[5], version) is None and icons.pixels(KNOWN[5]) is None


def test_the_request_holds_nothing_of_the_player(make, server):
    icons = make()
    icons.want([RED])
    settled(icons)
    [headers] = server.headers
    assert headers == {"Accept-Encoding": "identity", "Host": headers["Host"], "User-Agent": "LeafPeek", "Accept": "image/png", "Connection": "close"}


def test_no_thread_starts_before_an_icon_is_asked_for(make):
    icons = make()
    icons.want([])
    icons.want([999999999, 0, -1, 10**400])
    icons.versions([RED])
    assert not icons._threads


def test_an_item_that_is_not_in_the_table_causes_no_request(make, server):
    icons = make()
    icons.want([999999999, 1, RED, 0, -5])
    settled(icons)
    assert server.asked == [RED]


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_a_redirect_is_not_followed(status, make, server):
    with icon_server() as elsewhere:
        for number, target in ((0, server), (1, elsewhere)):
            def send(request, to=target.address.format(KNOWN[9])):
                request.send_response(status)
                request.send_header("Location", to)
                request.send_header("Content-Length", "0")
                request.end_headers()
            server.answers[KNOWN[number]] = send
        icons = make()
        icons.want([KNOWN[0]])
        settled(icons)
        icons.want([KNOWN[1]])
        move(icons, 60)
        settled(icons)
        move(icons, 120)
        settled(icons)
        assert KNOWN[9] not in server.asked and elsewhere.asked == [] and {KNOWN[0], KNOWN[1]} <= set(server.asked)
        assert icons.versions(KNOWN) == {}


# ------------------------------------------------------------------------------------------------------- bad answers


@pytest.mark.parametrize("data", BAD.values(), ids=BAD.keys())
def test_a_bad_answer_is_neither_kept_nor_given_out_nor_asked_for_again(data, make, server, tmp_path):
    server.answers[RED] = data
    icons = make()
    icons.want([RED])
    settled(icons)
    move(icons, 10 * DAY)
    icons.want([RED])
    settled(icons)
    assert server.asked == [RED] and icons.versions([RED]) == {} and icons.pixels(RED) is None
    assert not (tmp_path / "item-icons").exists()


def _without_length(size: int):
    def send(request):
        request.send_response(200)
        request.end_headers()
        request.wfile.write(built(ROWS, before=block(b"tEXt", b"x" * size)))
    return send


def test_the_size_is_limited_also_when_the_server_does_not_say_it(make, server):
    size = item_icons.MOST - len(built(ROWS, before=block(b"tEXt", b"")))
    server.answers |= {KNOWN[0]: _without_length(size), KNOWN[1]: _without_length(size + 1)}  # 64 KB, and one byte more
    icons = make()
    icons.want([KNOWN[0]])
    settled(icons)
    icons.want([KNOWN[1]])
    settled(icons)
    assert list(icons.versions(KNOWN)) == [str(KNOWN[0])]


@pytest.mark.parametrize("said", [True, False], ids=["the server says its size", "it does not"])
def test_a_file_that_is_too_large_is_left_without_waiting_for_the_rest(said, make, server):
    over = threading.Event()

    def endless(request):
        request.send_response(200)
        if said:
            request.send_header("Content-Length", str(item_icons.MOST + 1))
        request.end_headers()
        if not said:
            request.wfile.write(b"x" * (item_icons.MOST + 1))
        over.wait(SAFETY)

    server.answers[RED] = endless
    icons = make()
    icons.want([RED])
    try:
        settled(icons)
        assert icons._given_up == {RED}  # refused for its size: a time that ran out would leave it in the queue
    finally:
        over.set()


def test_an_answer_that_goes_on_past_the_time_limit_is_given_up(make, server):
    began, late = threading.Event(), threading.Event()

    def slowly(request):
        data = png(picture())
        request.send_response(200)
        request.send_header("Content-Length", str(len(data)))
        request.end_headers()
        request.wfile.write(data[:30])
        began.set()
        assert late.wait(SAFETY)
        request.wfile.write(data[30:])

    server.answers[RED] = slowly
    icons = make()
    icons.want([RED])
    assert began.wait(SAFETY)
    move(icons, item_icons.WHOLE + 1)
    late.set()
    settled(icons)
    assert icons.versions([RED]) == {} and list(icons._fetch) == [RED]  # to be tried again later


def test_a_server_that_never_answers_is_given_up(make, server, monkeypatch, caplog):
    monkeypatch.setattr(item_icons, "ANSWER", 0.05)
    server.gate.clear()
    icons = make()
    with caplog.at_level(logging.INFO, "leafpeek"):
        icons.want([RED])
        settled(icons)
    assert list(icons._fetch) == [RED] and "no answer in time" in caplog.text


def test_a_connection_that_ends_early_is_tried_again(make, server):
    def half(request):
        request.send_response(200)
        request.send_header("Content-Length", "500")
        request.end_headers()
        request.wfile.write(png(picture())[:40])

    server.answers[RED] = half
    icons = make()
    icons.want([RED])
    settled(icons)
    del server.answers[RED]
    move(icons, 60)
    settled(icons)
    assert server.asked == [RED, RED] and list(icons.versions([RED])) == [str(RED)]


def _raw(data: bytes):
    def send(request):
        request.wfile.write(data)
        request.close_connection = True
    return send


@pytest.mark.parametrize("data", [b"", b"\0\xff\n\n", b"HTTP/1.0 twohundred\r\n\r\n", b"HTTP/1.0 200 OK\r\nContent-Length: -5\r\n\r\n",
                                  b"HTTP/1.0 200 OK\r\nContent-Length: " + b"9" * 5000 + b"\r\n\r\n", b"HTTP/1.0 200 OK\r\n" + b"X: y\r\n" * 200 + b"\r\n",
                                  b"HTTP/1.0 200 OK\r\nX: " + b"y" * 70000 + b"\r\n\r\n", b"HTTP/1.0 302 \r\nLocation: http://[\r\n\r\n",
                                  b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\nzz\r\n", b"HTTP/1.0 999 x\r\n\r\n"],
                         ids=["nothing", "not HTTP", "no status", "a length below 0", "a huge length", "many headers", "a long header",
                              "a bad redirect", "bad pieces", "no such status"])
def test_whatever_a_server_sends_the_downloads_go_on(data, make, server):
    server.answers[KNOWN[0]] = _raw(data)
    icons = make()
    icons.want([KNOWN[0]])
    settled(icons)
    icons.want([KNOWN[1]])
    for pause in (60, 120, 240):
        move(icons, pause)
        settled(icons)
    assert list(icons.versions(KNOWN)) == [str(KNOWN[1])] and all(thread.is_alive() for thread in icons._threads)


# ------------------------------------------------------------------------------------------------------- how often it asks


def test_at_most_two_downloads_at_once(make, server):
    server.gate.clear()
    icons = make()
    icons.want(KNOWN[:20])
    server.until(lambda: server.open == 2)
    with icons._changed:
        assert icons._changed.wait_for(lambda: not icons._look and len(icons._busy) == 2, SAFETY)
        assert len(icons._fetch) == 18 and icons._downloads == 2
    server.gate.set()
    settled(icons)
    assert sorted(server.asked) == KNOWN[:20] and server.most == 2 and len(icons.versions(KNOWN)) == 20


def test_each_is_asked_for_once_however_often_it_is_wanted(make, server):
    server.gate.clear()
    icons = make()
    for _ in range(5):
        icons.want(KNOWN[:3])
    server.until(lambda: server.open == 2)
    icons.want(KNOWN[:3])
    server.gate.set()
    settled(icons)
    icons.want(KNOWN[:3])
    settled(icons)
    assert sorted(server.asked) == KNOWN[:3]


def test_after_a_failure_it_waits_a_minute_then_two_and_never_more_than_an_hour(make, server, caplog):
    server.usual = 500
    icons = make()
    with caplog.at_level(logging.INFO, "leafpeek"):
        icons.want([KNOWN[0]])
        settled(icons)
        icons.want(KNOWN[:20])
        settled(icons)
        asked = 1
        for pause in [60, 120, 240, 480, 960, 1920, *[3600] * 44]:
            assert len(server.asked) == asked
            move(icons, pause - 1)
            settled(icons)
            assert len(server.asked) == asked, f"asked before {pause} seconds were over"
            move(icons, 1)
            settled(icons)
            asked += 1
            assert len(server.asked) == asked, "one is tried alone after a pause"
        assert len(caplog.records) == 1 and "the answer was 500" in caplog.text  # after 51 failures
        assert set(server.asked) == set(KNOWN[:20])  # each failed one went to the end of the queue
        server.usual = None
        move(icons, 3600)
        settled(icons)
    assert len(icons.versions(KNOWN)) == 20 and [r.levelname for r in caplog.records] == ["WARNING", "INFO"]
    server.usual = 500
    icons.want([KNOWN[30]])
    settled(icons)
    asked = len(server.asked)
    move(icons, 60)  # a success ended the doubling
    settled(icons)
    assert len(server.asked) == asked + 1


def test_the_pause_is_a_wait_of_its_own_length(make, server):
    server.usual = 500
    icons = make()
    icons.want([RED])
    settled(icons)
    move(icons, 45)
    waits = icons._clock.waits
    while waits.get(timeout=SAFETY) != 15:  # queue.Empty when no thread asks to wait for the 15 seconds that are left
        pass


def test_the_real_clock_waits_for_a_change_or_the_time():
    changed, clock = threading.Condition(), Clock()
    with changed:
        clock.wait(changed, 0.001)  # returns by itself
    assert clock.now() <= clock.now() and clock.today() > 1_700_000_000


def test_two_that_fail_together_pause_once(make, server):
    server.usual = 500
    server.gate.clear()
    icons = make()
    icons.want(KNOWN[:2])
    server.until(lambda: server.open == 2)
    server.gate.set()
    settled(icons)
    assert icons._pause == 60


def test_an_item_without_an_icon_is_never_asked_for_again_and_others_go_on(make, server, caplog):
    server.answers[KNOWN[0]] = 404
    icons = make()
    with caplog.at_level(logging.INFO, "leafpeek"):
        icons.want([KNOWN[0]])
        settled(icons)
        icons.want([KNOWN[0], KNOWN[1]])
        settled(icons)
        move(icons, 40 * DAY)
        icons.want([KNOWN[0]])
        settled(icons)
    assert server.asked == [KNOWN[0], KNOWN[1]] and not caplog.records


def test_the_log_holds_nothing_the_server_sent(make, server, caplog):
    server.answers = {KNOWN[0]: _raw(b"MARKER nonsense\r\n\r\n"), KNOWN[1]: _raw(b"HTTP/1.0 500 MARKER\r\n\r\n"), KNOWN[2]: b"MARKER"}
    for item_id in KNOWN[:3]:
        icons = make()
        with caplog.at_level(logging.DEBUG, "leafpeek"):
            icons.want([item_id])
            settled(icons)
    assert len(caplog.records) == 3 and "MARKER" not in caplog.text


# ------------------------------------------------------------------------------------------------------- keeping


def test_a_kept_icon_is_shown_after_a_restart_with_no_request_and_while_the_network_hangs(make, server):
    first = make()
    first.want(KNOWN[:3])
    settled(first)
    versions, asked = first.versions(KNOWN), len(server.asked)
    first.close()
    server.gate.clear()
    again = make()
    again.want(KNOWN[10:12])
    server.until(lambda: server.open == 2)  # both downloads hang
    again.want(KNOWN[:3])
    with again._changed:
        assert again._changed.wait_for(lambda: len(again._icons) == 3, SAFETY)
    assert again.versions(KNOWN) == versions and len(server.asked) == asked + 2


def test_a_kept_icon_is_shown_during_a_pause(make, server):
    first = make()
    first.want([RED])
    settled(first)
    server.usual = 500
    again = make()
    again.want([KNOWN[5]])
    settled(again)
    again.want([RED])
    settled(again)
    assert again.versions([RED]) == first.versions([RED])


@pytest.mark.parametrize("days, asked", [(29, False), (31, True), (-400, True)])
def test_an_old_icon_is_shown_at_once_and_asked_for_once(days, asked, make, server, tmp_path):
    first = make()
    first.want([RED])
    settled(first)
    old = first.versions([RED])
    path, clock = tmp_path / "item-icons" / f"{RED}.png", HandClock()
    os.utime(path, (clock.day - days * DAY,) * 2)
    server.gate.clear()
    server.answers[RED] = png(picture(7, across=9))
    again = make(clock=clock)
    again.want([RED])
    if asked:
        server.until(lambda: server.open == 1)
        assert again.versions([RED]) == old  # while the new one is on its way
        server.gate.set()
    settled(again)
    assert len(server.asked) == 1 + asked and (again.versions([RED]) != old) == asked
    if asked:
        assert again.pixels(RED).shape == (5, 9, 4) and path.read_bytes() == again.png(RED, again.versions([RED])[str(RED)])
        assert again.png(RED, old[str(RED)]) is None


def test_an_old_icon_stays_when_the_site_has_none_any_more(make, server, tmp_path):
    first = make()
    first.want([RED])
    settled(first)
    clock = HandClock()
    os.utime(tmp_path / "item-icons" / f"{RED}.png", (clock.day - 31 * DAY,) * 2)
    server.answers[RED] = 404
    again = make(clock=clock)
    again.want([RED])
    settled(again)
    assert len(server.asked) == 2 and again.versions([RED]) == first.versions([RED])


@pytest.mark.parametrize("damage", [b"", b"text", png(picture())[:-5], b"x" * (item_icons.MOST + 10), None], ids=["empty", "text", "cut", "large", "a folder"])
def test_a_damaged_kept_file_is_fetched_again(damage, make, server, tmp_path):
    path = tmp_path / "item-icons" / f"{RED}.png"
    path.parent.mkdir()
    path.mkdir() if damage is None else path.write_bytes(damage)
    icons = make()
    icons.want([RED])
    settled(icons)
    assert server.asked == [RED] and list(icons.versions([RED])) == [str(RED)]
    if damage is not None:
        assert path.read_bytes() == icons.png(RED, icons.versions([RED])[str(RED)])


def test_two_on_one_folder_leave_one_whole_file(make, server, tmp_path, monkeypatch):
    both, real = threading.Barrier(2, timeout=SAFETY), os.replace

    def together(new, path):
        both.wait()  # both have written their own file, and move it in at once
        real(new, path)

    monkeypatch.setattr(item_icons.os, "replace", together)
    first, second = make(), make()
    first.want([RED])
    second.want([RED])
    settled(first)
    settled(second)
    [file] = (tmp_path / "item-icons").iterdir()
    assert file.name == f"{RED}.png" and file.read_bytes() == written_again(png(picture(RED))) and len(server.asked) == 2


def test_a_file_another_leafpeek_has_open_is_left_and_the_icon_used_from_memory(make, server, tmp_path, monkeypatch, caplog):
    path = tmp_path / "item-icons" / f"{RED}.png"
    path.parent.mkdir()
    path.write_bytes(b"old")

    def refuse(*_):
        raise PermissionError("in use")  # as Windows answers

    monkeypatch.setattr(item_icons.os, "replace", refuse)
    icons = make()
    icons.want([RED])
    settled(icons)
    assert icons.versions([RED]) and [p.name for p in path.parent.iterdir()] == [path.name] and path.read_bytes() == b"old" and not caplog.records


def test_a_folder_that_cannot_be_written_is_said_once_and_icons_stay_in_memory(make, server, tmp_path, caplog):
    (tmp_path / "item-icons").write_text("a file is here", encoding="utf-8")
    icons = make()
    icons.want(KNOWN[:5])
    settled(icons)
    assert len(icons.versions(KNOWN)) == 5 and len(caplog.records) == 1 and "cannot be kept" in caplog.text


# ------------------------------------------------------------------------------------------------------- off, and the end


def test_off_empties_the_queue_at_once_and_on_again_icons_come(make, server):
    server.gate.clear()
    icons = make()
    icons.want(KNOWN[:10])
    server.until(lambda: server.open == 2)
    with icons._changed:
        assert icons._changed.wait_for(lambda: not icons._look, SAFETY)
    icons.turn(False)
    assert icons.versions(KNOWN) is None
    icons.want(KNOWN[10:20])
    server.gate.set()
    settled(icons)
    assert len(server.asked) == 2
    first = server.asked[0]
    assert icons.pixels(first) is None and icons.png(first, icons._icons[first].version) is None
    icons.turn(True)
    assert len(icons.versions(KNOWN)) == 2
    icons.want(KNOWN[:10])
    settled(icons)
    assert len(icons.versions(KNOWN)) == 10 and len(server.asked) == 10


def test_turning_off_and_on_does_not_shorten_a_pause(make, server):
    server.usual = 500
    icons = make()
    icons.want([RED])
    settled(icons)
    icons.turn(False)
    icons.turn(True)
    icons.want([RED])
    settled(icons)
    assert server.asked == [RED]


def test_nothing_waits_for_a_download(make, server, tmp_path):
    server.gate.clear()
    icons = make()
    icons.want(KNOWN[:4])
    server.until(lambda: server.open == 2)
    asked = threading.Event()

    def everything():
        icons.want(KNOWN[:6])
        icons.versions(KNOWN)
        icons.png(KNOWN[0], "00000000")
        icons.pixels(KNOWN[0])
        icons.turn(False)
        icons.turn(True)
        icons.close()
        asked.set()

    threading.Thread(target=everything).start()
    assert asked.wait(SAFETY) and server.open == 2  # both downloads were still held back
    server.gate.set()
    for thread in icons._threads:
        thread.join(SAFETY)
    assert not any(thread.is_alive() for thread in icons._threads) and len(server.asked) == 2
    assert not (tmp_path / "item-icons").exists()  # nothing is written once LeafPeek ends


def test_the_threads_end_during_a_pause(make, server):
    server.usual = 500
    icons = make()
    icons.want([RED])
    settled(icons)
    icons.close()
    icons.want([KNOWN[5]])
    for thread in icons._threads:
        thread.join(SAFETY)
    assert not any(thread.is_alive() for thread in icons._threads) and server.asked == [RED]


def test_a_port_nobody_listens_on_is_a_failure_like_another(make, caplog):
    with socket.create_server(("127.0.0.1", 0)) as closed:
        port = closed.getsockname()[1]
    icons = make(address=f"http://127.0.0.1:{port}/" + "{}.png")
    icons.want([RED])
    settled(icons)
    assert icons._pause == 60 and len(caplog.records) == 1


def test_opencv_never_sees_a_file_that_the_check_refuses(monkeypatch):
    monkeypatch.setattr(cv2, "imdecode", lambda *_: pytest.fail("OpenCV was given a refused file"))
    for data in BAD.values():
        with pytest.raises(BadPicture):
            written_again(data)
