import ctypes
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import host

lib = ctypes.CDLL(str(Path(__file__).resolve().parent/"revision2"/"offline.dll"))
lib.lookup.argtypes = [ctypes.c_char_p]
lib.frame.argtypes = [ctypes.c_int,ctypes.c_char_p,ctypes.c_void_p]
token = "0123456789abcdef"*2


def snapshot(hit=None, handle=1, packets=1, size=64):
    return json.dumps({"nftables":[{"rule":dict(family="inet",table="btwn_g02",
        handle=i+handle,expr=[{"counter":{"packets":packets*int(i==hit),"bytes":size*int(i==hit)}},{"drop":None}])}
        for i in range(4)]}).encode()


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

    def test_four_capabilities(self):
        lib.cap_line.argtypes=[ctypes.c_int,ctypes.c_char_p]
        fields=["CapEff","CapPrm","CapInh","CapAmb"]
        def check(names, value="0000000000000000"):
            seen=0
            for name in names:
                mask=value if name=="CapInh" else "0000000000000000"
                seen=lib.cap_line(seen,f"{name}:\t{mask}\n".encode())
                if seen<0:
                    return False
            return seen==15
        self.assertTrue(check(fields))
        for name in fields:
            self.assertFalse(check([x for x in fields if x!=name]))
            self.assertFalse(check(fields+[name]))
        for value in ("0000000000000001","8000000000000000","000","", "000000000000000x"):
            self.assertFalse(check(fields,value))

    def test_receipts(self):
        rx=f"receive echo {token} 12 1 READY\nreceive echo {token} 12 2 ACCEPTED 172.26.0.1 43210\nreceive echo {token} 12 3 CHALLENGE_ECHOED\n"
        def peer(data):
            return host._check_pair("echo",token,"ECHO_MATCH",data.encode())
        self.assertEqual(peer(rx),dict(address="172.26.0.1",port=43210))
        for edited in (rx.replace("43210","0"),rx.replace("43210","65536"),
                       rx.replace("172.26.0.1","invalid"),rx.replace("12 3","13 3"),
                       rx.replace("12 3","12 1"),rx.replace(token,"x"),rx.splitlines()[0]):
            with self.assertRaises(ValueError):
                peer(edited)

    def test_tcp_attribution(self):
        for case,port in host.TCP_PORTS.items():
            src = 3306 if case=="new3306" else 43771
            tx = f"send {case} {token} 707 "
            rx = f"receive {case} {token} 700 "
            sent = tx+"10 START\n"+tx+f"30 SOCKET {src} {port} 992 2 1 0 0 0 0\n"
            seen = rx+"1 READY\n"+rx+f"20 WITNESS {src} {port} 992\n"+rx+"4000000001 NO_DELIVERY\n"
            def check(a,b):
                return host._check_pair(case,token,a.encode(),b.encode())
            self.assertEqual(check(sent,seen)["inode"],992)
            for bad in [seen.replace("992","997"),seen.replace("20 WITNESS","31 WITNESS"),
                        seen.replace("700 ","707 "),seen.replace(token,"foreign"),
                        seen.replace(f"WITNESS {src}", "WITNESS 42"),
                        seen.splitlines()[0]+"\n"+seen.splitlines()[-1]]:
                with self.assertRaises(ValueError):
                    check(sent,bad)
            for stats in ("2 2 0 0 1 1","2 1 0 0 1 0","2 1 0 0 0 1","2 1 1 0 0 0",
                          "2 1 0 1 0 0","1 1 0 0 0 0","2 1 0 0","2 0 0 0 0 0"):
                with self.assertRaises(ValueError):
                    check(sent.replace("2 1 0 0 0 0",stats),seen)
            with self.assertRaises(ValueError):
                check(tx+"10 START\n"+tx+"30 SYN_PENDING\n",seen)

    def test_tcp_counter_evidence(self):
        for case in host.TCP_PORTS:
            index=host.FAMILIES[case]
            size=80 if index==2 else 60
            base=snapshot()
            host._deltas(case,base,base,snapshot(index,size=size))
            for bad in [snapshot(index,packets=2,size=2*size),snapshot(index,size=size+1),
                        snapshot(index,packets=2,size=size),snapshot(index+1,size=size)]:
                with self.assertRaises(ValueError):
                    host._deltas(case,base,base,bad)

    def test_counter_evidence(self):
        for case,index in host.FAMILIES.items():
            base=snapshot()
            host._deltas(case,base,base,snapshot(index,size=80 if index==2 else 60))
            for bad in [snapshot(),snapshot((index+1)%4),snapshot(index,10)]:
                with self.assertRaises((RuntimeError,ValueError)):
                    host._deltas(case,base,base,bad)

    def test_supervised_windows(self):
        import tempfile
        from unittest.mock import Mock
        guard=host.read_guard()
        for fault in ("ok","echo","stale","early","pid","stderr","exit","background",
                      "trailing","clock","drift","missing","unrelated","timeout"):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as tmp:
                case="echo" if fault=="echo" else "udp4"
                base=snapshot()
                end=snapshot(0 if case=="echo" else 1)
                first=end if fault=="background" else base
                last={"drift":snapshot(1,3),"missing":base,"unrelated":snapshot(3)}.get(fault,end)
                tail=snapshot(3) if fault=="trailing" else end
                guard.update(ROOT=Path(tmp),receipt=Mock(return_value=("stub",b"prior",base)))
                nft=Mock(side_effect=[first,last])
                mod=dict(nft=nft,verify=Mock())
                def launch(folder,role,name,nonce):
                    child=Mock(pid=101 if role=="receive" else 102)
                    child.poll.return_value=None
                    child.wait.return_value=1 if fault=="exit" else 0
                    if fault=="timeout":
                        child.wait.side_effect=TimeoutError
                    out=folder/(role+".out")
                    (folder/(role+".err")).write_bytes(b"bad" if fault=="stderr" else b"")
                    prefix=f"receive {name} {nonce} 11 "
                    if role=="receive":
                        out.write_text(prefix+"1 READY\n")
                    else:
                        pid=11 if fault=="pid" else 22
                        tx=f"send {name} {nonce} {pid} "
                        data=tx+"2 START\n"+tx+"3 DATAGRAM_SENT\n"
                        if fault=="stale":
                            data=data.replace(nonce,"0")
                        out.write_text(data)
                        stamp=2 if fault=="early" else 4000000001
                        with (folder/"receive.out").open("a") as f:
                            f.write(prefix+f"{stamp} NO_DELIVERY\n")
                    return child

                def echo(nonce):
                    path=Path(tmp)/"h3-fixture-window"/nonce/"receive.out"
                    prefix=f"receive echo {nonce} 11 "
                    with path.open("a") as f:
                        f.write(prefix+"2 ACCEPTED 172.26.0.1 55555\n"+prefix+"3 CHALLENGE_ECHOED\n")
                    return "ECHO_MATCH"

                tick=iter(range(0,200_000_000_000,2_000_000_000 if fault=="clock" else 1000))
                with patch.object(host,"read_guard",return_value=guard), \
                     patch.object(host.runpy,"run_path",return_value=mod), \
                     patch.object(host,"_launch",side_effect=launch), \
                     patch.object(host,"echo_client",side_effect=echo), \
                     patch.object(host.time,"monotonic_ns",side_effect=lambda:next(tick)), \
                     patch.object(host,"observe",side_effect=[(base,base),(base,tail)]):
                    if fault in ("ok","echo"):
                        folder=host.run_case(case)
                        record=json.loads((folder/"record.json").read_bytes())
                        self.assertEqual(record["status"],"SCOPED_WINDOW_ONLY")
                        self.assertIn("end.json",record["files"])
                        if fault=="echo":
                            self.assertEqual(record["peer"]["port"],55555)
                    else:
                        with self.assertRaises((ValueError,RuntimeError,TimeoutError)):
                            host.run_case(case)
                        with self.assertRaises(FileExistsError):
                            host.run_case(case)
                        failed=next(Path(tmp).rglob("record.json"))
                        self.assertEqual(json.loads(failed.read_bytes())["status"],"STOPPED")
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
