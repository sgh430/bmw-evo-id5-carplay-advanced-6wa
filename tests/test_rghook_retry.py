"""v2.9.01: guidance already running on the phone when CarPlay connects.

rghook.c is built for this computer with a fake clock and a capturing write():
- no route-guidance message 10 s after StartRouteGuidanceUpdates -> ask once more, never twice;
- guiding but the current maneuver never arrived for 10 s -> Start again once, never twice;
- a healthy session (messages arrived, maneuver known) -> nothing, however long.

v2.9.12: a route active then ended within 30 s of the link's first guidance message and still
ended -> Start again 5 s after the end, once more 60 s later, at most twice; a route that
comes back cancels it, and a late end (30 s or more in) does nothing.

v2.9.15: both restarts are Start only, never Stop (0x5203): Kakao/Naver flicker route_state
just after connecting, and a Stop in that flicker ends guidance for good (Wide View 1.1.42).
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARNESS = r'''
#define read rg_read_hook
#define write rg_write_hook
#include "rghook.c"
#undef read
#undef write
extern int open(const char *, int, ...); extern int close(int);
extern int printf(const char *, ...); extern long strtol(const char *, char **, int);
static u32 fake_ms;
static int fake_clock(int clk, struct rg_ts *t) {
  (void)clk;
  t->sec = fake_ms / 1000;
  t->nsec = (fake_ms % 1000) * 1000000L;
  return 0;
}
static unsigned char sent[4096];
static unsigned sent_len;
static long cap_write(int fd, const void *b, size_t n) {
  (void)fd;
  memcpy(sent + sent_len, b, n);
  sent_len += (unsigned)n;
  return (long)n;
}
static int h_open(const char *p, int f, ...) { return f ? open(p, 0x241, 0644) : open(p, 0); }
static void show(const char *what) { /* the message ids sent since the last show(), then forget them */
  printf("%s:", what);
  for (unsigned i = 0; i + 15 <= sent_len;) {
    unsigned ln = (sent[i + 2] << 8) | sent[i + 3];
    printf(" %04x", (sent[i + 13] << 8) | sent[i + 14]);
    i += ln;
  }
  printf("\n");
  sent_len = 0;
}
int main(int argc, char **argv) {
  (void)argc;
  r_open = h_open; r_write = cap_write; r_close = close;
  r_clock = fake_clock;
  inited = 1; logfd = -1;
  transport_fd = 99; ctl_sess = 1; last_out_seq = 10; last_in_seq = 20;
  int mode = (int)strtol(argv[1], 0, 10);
  fake_ms = 1000;
  inject_start();
  show("first");
  if (mode == 0) {          /* silence: one more ask at 10 s, none after */
    fake_ms = 10999; rg_retry_step(); show("before10");
    fake_ms = 11000; rg_retry_step(); show("at10");
    fake_ms = 40000; rg_retry_step(); show("later");
  } else if (mode == 1) {   /* guiding, current maneuver missing: start again once */
    rg_got = 1;
    st.has_cur = 1; st.cur_idx = 5; st.route_state = 1;
    fake_ms = 2000; rg_retry_step(); show("seen");
    fake_ms = 11999; rg_retry_step(); show("before10");
    fake_ms = 12000; rg_retry_step(); show("at10");
    fake_ms = 40000; rg_retry_step(); show("later");
  } else if (mode == 2) {   /* healthy: nothing ever */
    rg_got = 1;
    st.has_cur = 1; st.cur_idx = 5; st.route_state = 1;
    st.man[0].used = 1; st.man[0].idx = 5;
    fake_ms = 60000; rg_retry_step(); show("healthy");
  } else if (mode == 3) {   /* v2.9.12: early end, restart at 5 s and again 60 s on, never a third */
    rg_got = 1;
    fake_ms = 1000; rg_early_note(1);
    fake_ms = 5000; st.route_state = 0; rg_early_note(0);
    fake_ms = 10000; rg_retry_step(); show("before5");
    fake_ms = 10001; rg_retry_step(); show("at5");
    fake_ms = 70000; rg_retry_step(); show("before60");
    fake_ms = 70001; rg_retry_step(); show("at60");
    fake_ms = 200000; rg_retry_step(); show("later");
  } else if (mode == 4) {   /* v2.9.12: the route comes back before 5 s: cancelled */
    rg_got = 1;
    fake_ms = 1000; rg_early_note(1);
    fake_ms = 5000; st.route_state = 0; rg_early_note(0);
    fake_ms = 8000; st.route_state = 1; rg_early_note(1);
    fake_ms = 120000; rg_retry_step(); show("back");
  } else if (mode == 5) {   /* v2.9.12: an end 30 s in is a normal end: nothing */
    rg_got = 1;
    fake_ms = 1000; rg_early_note(1);
    fake_ms = 31001; st.route_state = 0; rg_early_note(0);
    fake_ms = 200000; rg_retry_step(); show("late");
  } else {                  /* v2.9.12: mid-fragment the restart waits for a safe point */
    rg_got = 1;
    fake_ms = 1000; rg_early_note(1);
    fake_ms = 5000; st.route_state = 0; rg_early_note(0);
    out_left = 3;
    fake_ms = 10000; rg_retry_step(); show("held");
    out_left = 0;
    fake_ms = 10300; rg_retry_step(); show("safe");
  }
  return 0;
}
'''


class Retry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        src = Path(cls.dir, 'harness.c')
        src.write_text(HARNESS)
        cls.exe = str(Path(cls.dir, 'harness'))
        subprocess.run(['cc', '-O1', '-I', str(ROOT / 'src'), str(src), '-o', cls.exe],
                       check=True, capture_output=True, text=True)

    def run_mode(self, mode):
        env = dict(os.environ, RGHOOK_LOG=str(Path(self.dir, 'log')), RGHOOK_CFG=self.dir)
        out = subprocess.run([self.exe, str(mode)], check=True, capture_output=True, text=True, env=env).stdout
        return dict(line.split(': ', 1) if ': ' in line else (line[:-1], '')
                    for line in out.strip().splitlines())

    def test_silence_asks_once_more(self):
        r = self.run_mode(0)
        self.assertEqual(r['first'], '5200')
        self.assertEqual(r['before10'], '')
        self.assertEqual(r['at10'], '5200')
        self.assertEqual(r['later'], '')

    def test_missing_maneuver_asks_again_once_start_only(self):
        r = self.run_mode(1)
        self.assertEqual(r['first'], '5200')
        self.assertEqual(r['seen'], '')
        self.assertEqual(r['before10'], '')
        self.assertEqual(r['at10'], '5200')
        self.assertEqual(r['later'], '')

    def test_healthy_session_asks_nothing(self):
        r = self.run_mode(2)
        self.assertEqual(r['first'], '5200')
        self.assertEqual(r['healthy'], '')

    def test_early_end_restarts_twice_at_most(self):
        r = self.run_mode(3)
        self.assertEqual(r['before5'], '')
        self.assertEqual(r['at5'], '5200')
        self.assertEqual(r['before60'], '')
        self.assertEqual(r['at60'], '5200')
        self.assertEqual(r['later'], '')

    def test_route_back_cancels_early_restart(self):
        r = self.run_mode(4)
        self.assertEqual(r['back'], '')

    def test_late_end_does_nothing(self):
        r = self.run_mode(5)
        self.assertEqual(r['late'], '')

    def test_early_restart_waits_for_safe_point(self):
        r = self.run_mode(6)
        self.assertEqual(r['held'], '')
        self.assertEqual(r['safe'], '5200')


if __name__ == '__main__':
    unittest.main()
