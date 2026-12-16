"""Loopback integration tests; run with python -m unittest discover -s tests -v."""
import concurrent.futures
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST, PORT = '127.0.0.1', 12345

class Peer:
    def __init__(self):
        self.sock = socket.create_connection((HOST, PORT), timeout=3)
        self.reader = self.sock.makefile('rb')
    def send(self, line):
        self.sock.sendall((line+'\n').encode())
    def read(self):
        return self.reader.readline().decode().rstrip('\n')
    def expect(self, expected):
        # Join/leave notifications may interleave with replies.
        for _ in range(1000):
            line = self.read()
            if line == expected:
                return
            if not line.startswith('MSG SERVER '):
                raise AssertionError(f'Expected {expected!r}, received {line!r}')
        raise AssertionError(f'No reply matching {expected!r}')
    def close(self):
        self.reader.close()
        self.sock.close()

class ChatTests(unittest.TestCase):
    def setUp(self):
        self.peers = []
        self.server = subprocess.Popen([sys.executable, '-u', str(ROOT/'server.py')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(self.stop_server)
        for _ in range(100):
            if self.server.poll() is not None:
                self.fail('Server exited; ensure port 12345 is free')
            try:
                with socket.create_connection((HOST, PORT), timeout=.1):
                    return
            except OSError:
                time.sleep(.03)
        self.fail('Server did not start')
    def stop_server(self):
        for peer in self.peers:
            peer.close()
        self.server.terminate()
        self.server.wait(timeout=5)
    def peer(self, name=None):
        p = Peer(); self.peers.append(p)
        if name is not None:
            p.send('REG '+name)
            reply = p.read().split()
            self.assertEqual(reply[0], 'ACK')
            self.assertIn(name, reply[2:])
            self.assertEqual(int(reply[1]), len(reply[2:]))
        return p
    def test_registration_and_validation(self):
        self.peer('alice')
        p = self.peer()
        for name, error in [('alice',0), ('x'*33,1), ('two words',2), ('',4)]:
            p.send('REG '+name); p.expect(f'ERR {error}')
        p.send('REG bob'); p.expect('ACK 2 alice bob')
        p.send('REG another'); p.expect('ERR 4')
    def test_broadcast_and_join(self):
        a = self.peer('alice'); b = self.peer('bob'); c = self.peer('carol')
        a.expect('MSG SERVER bob has joined the chat')
        a.send('MESG hello everyone')
        b.expect('MSG alice hello everyone'); c.expect('MSG alice hello everyone')
        # A subsequent reply verifies no broadcast echo preceded it.
        a.send('INVALID'); a.expect('ERR 4')
    def test_private_and_errors(self):
        a = self.peer('alice'); b = self.peer('bob'); c = self.peer('carol')
        a.send('PMSG bob secret'); b.expect('MSG alice secret')
        # A barrier broadcast from the same sender establishes ordering.
        a.send('MESG barrier'); c.expect('MSG alice barrier'); b.expect('MSG alice barrier')
        a.send('PMSG missing hello'); a.expect('ERR 3')
        a.send('PMSG bob'); a.expect('ERR 4')
    def test_unregistered_commands(self):
        p = self.peer()
        for cmd in ('MESG hi','PMSG bob hi','EXIT','INVALID'):
            p.send(cmd); p.expect('ERR 4')
    def test_exit_and_reuse(self):
        a = self.peer('alice'); b = self.peer('bob')
        b.send('EXIT'); b.expect('ACK 1 alice')
        a.expect('MSG SERVER bob has left the chat')
        self.assertEqual(b.read(), '')
        self.peer('bob')
    def test_abrupt_disconnect(self):
        a = self.peer('alice'); b = self.peer('bob')
        b.sock.shutdown(socket.SHUT_RDWR)
        a.expect('MSG SERVER bob has left the chat')
        self.peer('bob')
    def test_ascii_stream_framing(self):
        a = self.peer('alice'); b = self.peer('bob')
        a.sock.sendall(b'MESG frag'); time.sleep(.05)
        a.sock.sendall(b'mented\nMESG second\n')
        b.expect('MSG alice fragmented'); b.expect('MSG alice second')
    def test_110_concurrent_users(self):
        peers = [self.peer(f'user{i:03}') for i in range(110)]
        peers[0].send('MESG load-test')
        with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
            list(pool.map(lambda p: p.expect('MSG user000 load-test'), peers[1:]))
        # Each connected client sends to its next neighbor concurrently.
        def send(i):
            peers[i].send(f'PMSG user{(i+1)%110:03} ring-{i}')
        with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
            list(pool.map(send, range(110)))
            list(pool.map(lambda i: peers[i].expect(f'MSG user{(i-1)%110:03} ring-{(i-1)%110}'), range(110)))
        peers[-1].send('EXIT')
        peers[-1].expect('ACK 109 '+' '.join(f'user{i:03}' for i in range(109)))
        print('\nLoad check: 110 registered sockets, 109 broadcast deliveries, 110 private deliveries, exit ACK verified.', flush=True)
    def test_split_utf8_character(self):
        a = self.peer('alice'); b = self.peer('bob')
        a.sock.sendall(b'MESG caf\xc3'); time.sleep(.15)
        a.sock.sendall(b'\xa9\n')
        b.expect('MSG alice café')

if __name__ == '__main__':
    unittest.main(verbosity=2)
