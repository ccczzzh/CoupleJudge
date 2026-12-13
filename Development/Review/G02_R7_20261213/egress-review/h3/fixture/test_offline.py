import ctypes
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import host

lib = ctypes.CDLL(str(Path(__file__).resolve().with_name("offline.dll")))
lib.lookup.argtypes = [ctypes.c_char_p]
lib.frame.argtypes = [ctypes.c_int,ctypes.c_char_p,ctypes.c_void_p]
token = "0123456789abcdef"*2


def snapshot(hit=None, handle=1):
    return json.dumps({"nftables":[{"rule":dict(family="inet",table="btwn_g02",
        handle=i+handle,expr=[{"counter":{"packets":int(i==hit),"bytes":64*int(i==hit)}},{"drop":None}])}
        for i in range(4)]}).encode()


def evidence(case):
    row = dict(case=case,token=token,exit=0,stderr="",end_ns=5)
    event = "ECHO_MATCH" if case=="echo" else "DATAGRAM_SENT" if "udp" in case else "SYN_PENDING"
    sender = dict(row,id="client",start_ns=2,event=event)
    receiver = dict(row,id="listener",ready=True,ready_ns=1,
                    event="CHALLENGE_ECHOED" if case=="echo" else "NO_DELIVERY")
    return sender,receiver


class Offline(unittest.TestCase):
    @patch("host.runpy.run_path")
    @patch("host.read_guard")
    def test_observer(self, guard, load):
        from unittest.mock import Mock
        listing = ["-j","-a","list","ruleset"]
        guard.return_value = dict(ROOT="stub",MERGE="approved",LIST=listing,
            receipt=Mock(return_value=("stub",b"before",b"installed")),compare=Mock())
        nft=Mock(return_value=b"current")
        live=Mock()
        load.return_value=dict(api=Mock(return_value={"sha":"approved"}),verify=Mock(),
                               live_guard=live,nft=nft)
        self.assertEqual(host.observe(),(b"installed",b"current"))
        self.assertEqual(live.call_count,2)
        load.return_value["api"].return_value={"sha":"drift"}
        with self.assertRaises(ValueError):
            host.observe()
        nft.assert_called_once_with(listing)

    def test_c_cases_and_payloads(self):
        packet = ctypes.create_string_buffer(64)
        dns = bytes.fromhex("47320000000100000000000020")+token.encode()+b"\x07invalid\x00\x00\x01\x00\x01"
        for name in host.FAMILIES:
            idx = lib.lookup(name.encode())
            self.assertGreaterEqual(idx,0)
            size = lib.frame(idx,token.encode(),packet)
            expected = token.encode()
            if name.startswith("dns-"):
                expected = (b"\x00\x3a" if "tcp" in name else b"")+dns
            self.assertEqual(packet.raw[:size],expected)
        for name in [b"",b"127.0.0.11",b"forward",b"tcp4:80",b"example.invalid"]:
            self.assertEqual(lib.lookup(name),-1)
        for value in [b"",b"x"*32,b"0"*31,b"1"*33,b"A"*32]:
            self.assertEqual(lib.frame(0,value,packet),-1)
        self.assertEqual(lib.frame(-1,token.encode(),packet),-1)

    def test_counter_evidence(self):
        for case, index in host.FAMILIES.items():
            sender,receiver = evidence(case)
            base=snapshot()
            host.evaluate(case,token,sender,receiver,base,base,snapshot(index))
            for bad in [snapshot(),snapshot((index+1)%4),snapshot(index,10)]:
                with self.assertRaises((RuntimeError,ValueError)):
                    host.evaluate(case,token,sender,receiver,base,base,bad)
            for change in [dict(id="client"),dict(ready=False),dict(ready_ns=3),
                           dict(event="UNEXPECTED_DELIVERY"),dict(exit=1),dict(token="0"*32)]:
                with self.assertRaises(ValueError):
                    host.evaluate(case,token,sender,dict(receiver,**change),base,base,snapshot(index))

    @patch("host.socket.socket")
    def test_windows_echo(self, factory):
        conn=factory.return_value.__enter__.return_value
        conn.recv.side_effect=[token[:8].encode(),token[8:].encode()]
        self.assertEqual(host.echo_client(token),"ECHO_MATCH")
        conn.connect.assert_called_once_with(("127.0.0.1",11987))
        conn.sendall.assert_called_once_with(token.encode())
        for value in [b"",b"x"*32]:
            conn.recv.side_effect=[value]
            with self.assertRaises(ValueError):
                host.echo_client(token)


if __name__=="__main__":
    unittest.main(verbosity=2)
