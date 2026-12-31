"""v2.7: the polygons on a 6WA's HUD (Setup > 6WA cluster + HUD > Original arrows): the turn at the HUD's own pixels in the 126 x 77 buffer,
the lanes in the lane cells 9 / 10 under it, also while a speed-camera warning holds the rest; the original drawing without a HUD, with it
switched off, or without the lane cells. A MINI's distance bar hidden after another client wrote over our texts."""
import unittest

import test_hud_v1910_mini as M
import test_v26_6wa as T

ARROWS = 'touch hud_6wa_arrows\n'


class V27Wa(T.V26Wa):
    def polys(self, out, cells):
        got = []
        for l in out.splitlines():
            p = l.split()
            if l[:1].isdigit() and p[3] == '21d' and int(p[4] + p[5], 16) in cells:
                got.append([int(v, 16) for v in p[10:]])
        return got

    def points(self, out, cells):
        return [(q[i] << 8 | q[i + 1], q[i + 2] << 8 | q[i + 3]) for q in self.polys(out, cells) for i in range(0, len(q) - 3, 4)]

    def after(self, out, mark):
        return out[out.rindex(mark):]

    def test_on_the_hud(self):
        out = self.run_w(ARROWS + 'check\nman\nbar')
        self.assertIn('v2.7 6WA HUD: the guidance goes to the HUD', out)
        self.assertIn('WA 0', out)
        self.assertFalse(self.pics(out))
        turn, lanes = self.points(out, (5, 6)), self.points(out, (9, 10))
        self.assertTrue(turn and lanes)
        self.assertTrue(all(27 <= x < 99 and 0 <= y < 72 for x, y in turn), turn)
        self.assertGreater(max(y for x, y in turn) - min(y for x, y in turn), 50)
        self.assertTrue(all(0 <= x < 184 and 73 <= y <= 89 for x, y in lanes), lanes)
        self.assertEqual(len(self.polys(out, (9, 10))), 3)
        self.assertTrue([t for t in self.calls(out, '210', 3) if len(t) > 5])     # the distance stays the cluster's own text
        self.assertEqual(self.calls(out, '204', 0x16)[-1][2], '01')            # v2.9.07: the distance bar, as the fork had it
        self.assertTrue(self.calls(out, '227', 0x16))                           # its value (300 m)
        out = self.run_w(ARROWS + 'check\nbar\nbar0')                         # at 0 m the bar is hidden again
        self.assertEqual(self.calls(out, '204', 0x16)[-1][2], '00')

    def original(self, out):
        self.assertTrue(self.polys(out, (5, 6)))
        self.assertFalse(self.polys(out, (9, 10)))

    def test_without_a_hud(self):
        out = self.run_w('onhud 0\n' + ARROWS + 'check\nman')
        self.original(out)
        self.assertNotIn('v2.7 6WA HUD', out)

    def test_without_the_lane_cells(self):
        self.original(self.run_w('nolanes\n' + ARROWS + 'check\nman'))

    def test_hud_switched_off_on_the_road(self):
        out = self.run_w(ARROWS + 'check\nman\nonhud 0\nadds 4\ncheck\nman')
        self.assertIn('the guidance is not on the HUD: the original drawing', out)
        self.assertIn('WA 0 ON 0 SHOWN 0', out)                                   # drawn again whole
        self.original(self.after(out, 'the guidance is not on the HUD'))
        out = self.run_w(ARROWS + 'check\nman\nmute 1' + '\nadds 4\ncheck' * 6 + '\nman')
        self.original(self.after(out, 'the guidance is not on the HUD'))

    def test_bitmap_chosen_and_back(self):
        out = self.run_w(ARROWS + 'check\nman\nrmf hud_6wa_arrows\ncheck\nbgroute')
        self.assertEqual(len(self.pics(out)), 1)
        self.assertEqual([self.calls(out, '204', c)[-1][2] for c in (9, 10)], ['01', '00'])  # one empty, one hidden
        self.assertTrue(self.calls(out, '220', 9) and self.calls(out, '220', 10))
        out = self.run_w('check\nbgroute\nman\n' + ARROWS + 'check\nman')
        self.assertEqual(len(self.polys(self.after(out, 'the original arrows chosen'), (9, 10))), 3)

    def test_lanes_during_a_camera_warning(self):
        out = self.run_w(ARROWS + 'check\nman\nhold 1\nheldlanes\nheldlanes')
        self.assertFalse(self.polys(self.after(out, 'HELD 1'), (5, 6, 9, 10)))     # nothing changed, nothing sent
        out = self.after(self.run_w(ARROWS + 'check\nman\nhold 1\nnewlanes 1/1000/0;0/1000/90\nheldlanes\nheldlanes'), 'HELD 1')
        self.assertEqual(len(self.polys(out, (9, 10))), 2)
        self.assertFalse(self.polys(out, (5, 6)))
        self.assertFalse(self.calls(out, '204') + self.calls(out, '20e'))         # in place: the warning stays as it is
        out = self.after(self.run_w(ARROWS + 'check\nman\nhold 1\nnewlanes\nheldlanes'), 'HELD 1')
        self.assertEqual(len(self.calls(out, '220')), 1)                          # no lanes any more: emptied
        # v2.9.01: with the bitmap too: the picture hidden for the warning, the lanes in their cell in place, no visibility
        # call on the arrow buffers (the camera picture stays), and the cell emptied when the picture comes back. (The
        # distance already showed during the warning in the car, v2.7, so it is not touched.)
        # v2.9.02: in the car neither came (v2.9.01): the navigation burst had cleared g_onScreen before the lane step, and
        # the picture cell's and frame's visibility calls still went. Now the step needs guidance alone, both worker
        # branches take it, and no visibility call goes while the warning is up.
        out = self.run_w('check\nbgroute\nhold 1\nheld 1\nheldlanes\nheldlanes')
        seg = self.after(out, 'HELD 1')
        self.assertTrue(self.polys(seg, (9, 10)))
        self.assertFalse(self.calls(seg, '204') + self.calls(seg, '20e'))         # none at all: the camera picture stays
        self.assertIn('v2.9.03 6WA HUD: 3 lanes drawn in their cell during the speed camera warning', seg)
        self.assertEqual(seg.count('v2.9.03 6WA HUD'), 1)                         # once a warning
        out = self.run_w('check\nbgroute\nhold 1\nnavheld\nnavheld')              # the burst first: the navigation branch
        seg = self.after(out, 'HELD 1')
        self.assertTrue(self.polys(seg, (9, 10)))
        self.assertFalse(self.calls(seg, '204') + self.calls(seg, '20e'))
        out = self.run_w('check\nbgroute\nnavheld')                               # the BMW navigation guiding: no lanes of ours
        self.assertFalse(self.polys(self.after(out, 'WA 1'), (9, 10)))
        out = self.run_w('check\nbgroute\nhold 1\nheld 1\nheldlanes\nhold 0\nbgroute')
        seg = self.after(out, 'HELD 0')
        self.assertTrue(self.calls(seg, '220', 9) and self.calls(seg, '220', 10))  # v2.9.03: both cells emptied (a swap by
        self.assertEqual([self.calls(seg, '204', c)[-1][2] for c in (9, 10)], ['01', '00'])  # the navigation undone: shown
        self.assertFalse(self.polys(seg, (9, 10)))                                # empty, hidden empty; not drawn again
        # v2.9.03: the lanes kept drawn in the hidden cell under the bitmap (change only, nothing in the shown cell), so a
        # warning shows them at once; no visibility call while the warning is up, and the picture's return leaves no
        # duplicate row. v2.9.11: current lanes only, no HUD cache: lanes the navigation stops sending clear both cells
        # instead of staying on show through later warnings (the car, 2026-12-29)
        out = self.run_w('check\nbgroute\nlanebg\nlanebg')
        seg = self.after(out, 'WA 1')
        self.assertTrue(self.polys(seg, (10,)))                                   # the hidden cell holds the lanes
        self.assertFalse(self.polys(seg, (9,)))                                   # the shown cell stays empty under the picture
        self.assertIn('v2.9.03 6WA HUD: 3 lanes kept in the hidden lane cell under the bitmap', seg)
        self.assertEqual(seg.count('kept in the hidden lane cell'), 1)             # the second step changed nothing, sent nothing
        # stale lanes gone before a warning: the background step empties the hidden cell (the shown one is already empty),
        # and the warning then draws nothing and logs nothing
        out = self.run_w('check\nbgroute\nlanebg\nhold 0\nnewlanes\nlanebg\nlanebg\nhold 1\nheld 1\nheldlanes\nheldlanes')
        seg = out[out.index('HELD 0'):out.rindex('HELD 1')]
        self.assertEqual(len(self.calls(seg, '220', 10)), 1)                     # emptied once, the second step sent nothing
        self.assertFalse(self.polys(seg, (9, 10)))
        seg = self.after(out, 'HELD 1')
        self.assertFalse(self.polys(seg, (9, 10)))                                # no stale lanes in the warning
        self.assertFalse(self.calls(seg, '204') + self.calls(seg, '20e'))         # none at all: the camera picture stays
        self.assertNotIn('lanes drawn in their cell during the speed camera warning', seg)
        # stale lanes gone during a warning: both cells emptied in place, RemoveAll only, once
        out = self.run_w('check\nbgroute\nlanebg\nhold 1\nheld 1\nheldlanes\nnewlanes\nhold 1\nheldlanes\nheldlanes')
        seg = self.after(out, 'HELD 1')
        self.assertEqual(len(self.calls(seg, '220', 9)), 1)                      # the shown cell emptied
        self.assertEqual(len(self.calls(seg, '220', 10)), 1)                     # and the hidden one
        self.assertFalse(self.polys(seg, (9, 10)))
        self.assertFalse(self.calls(seg, '204') + self.calls(seg, '20e'))
        # v2.9.08: bitmap on, a long no-route stretch cleared the pair's record (miniLaneHide), then the route's lanes: the
        # background step restores the pair (one summary line), keeps the hidden cell drawn, and the warning shows the lanes;
        # while a warning holds, no restore and no visibility call
        out = self.run_w('check\nbgroute\nlaneclear\nlanebg\nlanebg\nhold 1\nheld 1\nheldlanes')
        seg = self.after(out, 'WA 1')
        self.assertIn('v2.9.08 6WA HUD: lane pair restored under the bitmap', seg)
        self.assertEqual(seg.count('lane pair restored'), 1)
        self.assertTrue(self.polys(seg, (10,)))
        seg = self.after(out, 'HELD 1')
        self.assertTrue(self.polys(seg, (9,)))
        self.assertFalse(self.calls(seg, '204') + self.calls(seg, '20e'))
        self.assertIn('lanes drawn in their cell during the speed camera warning', seg)
        out = self.run_w('check\nbgroute\nlaneclear\nhold 1\nheld 1\nlanebg')
        seg = self.after(out, 'HELD 1')
        self.assertNotIn('lane pair restored', seg)
        self.assertFalse(self.calls(seg, '204') + self.calls(seg, '20e'))
        out = self.run_w('check\nbgroute\nlanebg\nnewlanes\nhold 1\nheld 1\nheldlanes\nhold 0\nbgroute\nlanebg')
        seg = self.after(out, 'HELD 0')
        self.assertFalse(self.polys(seg, (9, 10)))                                # no duplicate row, and no cache refills the hidden cell
        self.assertNotIn('kept in the hidden lane cell', seg)
        # v2.9.13: guidance ended just before the warning, its clear deferred by it: the hidden cell still holds the last
        # lanes, and a swap by the BMW navigation would show them with no guidance. The warning step empties both cells
        # once (RemoveAll only, no visibility call); the next guidance draws its lanes from the navigation's data again
        out = self.run_w('check\nbgroute\nlanebg\nrouteoff\nhold 1\nheld 1\nheldlanes\nheldlanes\nrouteon\nheldlanes')
        seg = self.after(out, 'HELD 1')
        self.assertEqual(len(self.calls(seg, '220', 9)), 2)                       # emptied once, emptied again to redraw
        self.assertEqual(len(self.calls(seg, '220', 10)), 2)
        self.assertFalse(self.calls(seg, '204') + self.calls(seg, '20e'))         # none at all: the camera picture stays
        self.assertIn('v2.9.13 6WA HUD: no guidance during the speed camera warning: stale lanes cleared', seg)
        self.assertEqual(seg.count('stale lanes cleared'), 1)
        self.assertTrue(self.polys(seg, (9, 10)))                                 # the new guidance's lanes drawn again
        # polygon mode: the shown cell itself holds the lanes when the guidance ends into a warning
        out = self.run_w(ARROWS + 'check\nman\nrouteoff\nhold 1\nheldlanes\nheldlanes')
        seg = self.after(out, 'HELD 1')
        self.assertEqual(len(self.calls(seg, '220', 9)) + len(self.calls(seg, '220', 10)), 2)
        self.assertFalse(self.calls(seg, '204') + self.calls(seg, '20e'))
        self.assertFalse(self.polys(seg, (9, 10)))

    def test_warning_beginning_mid_tick(self):
        # v2.9.14: a warning that begins while the bitmap goes in: the tick looks again before its texts, hides the
        # bitmap and draws the lanes alone (no text, no visibility call over the factory's camera picture and speed
        # limit). The harness does not run the worker, so its wiring is checked by source and the step by its calls.
        hud = (T.B.ROOT / 'src' / 'hud.h').read_text()
        w = hud[hud.index('void *worker(void *) {'):]
        seg = w[w.index('bgRoute(g);'):]
        self.assertLess(seg.index('if (held() && !hasCopies() && waitAll(true)) {'), seg.index('drawManeuver(g, dn, du, 0);'))
        self.assertLess(seg.index('waHeldStep();'), seg.index('continue;'))
        self.assertLess(seg.index('continue;'), seg.index('if (g_barWas && !held())'))  # the texts' restore waits too
        out = self.run_w('check\nbgroute\nhold 1\nheld 1\nheldlanes')
        seg = self.after(out, 'HELD 1')
        self.assertTrue(self.calls(seg, '220', 0x13))                              # the bitmap hidden, RemoveAll only
        self.assertTrue(self.polys(seg, (9, 10)))                                  # the lanes alone drawn
        self.assertFalse(self.calls(seg, '210'))                                   # no street / distance / unit text
        self.assertFalse(self.calls(seg, '204') + self.calls(seg, '20e'))          # no panel / buffer visibility

    def test_route_end(self):
        out = self.run_w(ARROWS + 'check\nman\nclear')
        self.assertEqual([self.calls(out, '204', c)[-1][2] for c in (9, 10)], ['01', '00'])
        out = self.run_w('left')                                                   # after a finished session
        self.assertTrue(self.calls(out, '220', 9) and self.calls(out, '220', 10))
        self.assertFalse(self.calls(self.run_w('onhud 0\nleft'), '220', 9))

    def test_bytes_in_the_6was_order(self):
        """the runs as a MINI reads them, each 32-bit word after the first turned round"""
        out = self.run_w('check\nbgroute')
        b = b''.join(bytes.fromhex(l[5:])[10:] for l in out.splitlines() if l.startswith('C05F '))
        self.assertEqual(b[:4], bytes([0, 248, 0, 77]))
        self.assertEqual((b[7] & 0x80, b[6], b[5]), (0x80, 0x80, 0))               # the first run: a black pixel many times


class V27MiniBar(M.HudV1910Mini):
    def test_bar_hidden_after_texts_written_over(self):
        self.car('mini')
        out = self.run_h('switches', 'registry 0101 0', 'fit 78 48', 'lanes', 'othertext', 'clear')
        c = self.calls(out, out.index('COVER 1'))
        self.assertIn((0x204, bytes([0, 0x16, 0])), c)


def load_tests(loader, tests, pattern):  # this file's own tests
    return unittest.TestSuite([V27Wa(n) for n in sorted(V27Wa.__dict__) if n.startswith('test_')] +
                              [V27MiniBar('test_bar_hidden_after_texts_written_over')])


if __name__ == '__main__':
    unittest.main()
