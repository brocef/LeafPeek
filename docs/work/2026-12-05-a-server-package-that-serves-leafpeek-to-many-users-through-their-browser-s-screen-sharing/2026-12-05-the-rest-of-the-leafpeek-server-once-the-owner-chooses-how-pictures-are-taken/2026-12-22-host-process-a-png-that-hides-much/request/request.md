A PNG can carry text beside its pixels, compressed. A 7 MB file with much of it around a picture of 64 x 64 held the decoder for 5.6 seconds; memory stayed low. `leafpeek host-process` takes such a picture as `P` today, and on a server it comes from a player's browser.

**The harm:** only that player's own process stands still. It uses one core while it does.

**Wanted:** a `P` is refused, or its extra parts are left out, before the decoder reads them. The chunks a picture needs are few (`IHDR`, `PLTE`, `IDAT`, `IEND` and `tRNS`); Chrome and OpenCV may write a few harmless ones more, so look at what real files hold first. Programs that push pictures today must not be refused for a colour profile or a time.

Origin: the review of server part 6a's spec, whose new messages take only the chunks they need.
