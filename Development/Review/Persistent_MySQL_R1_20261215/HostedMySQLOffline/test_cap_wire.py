import unittest
from cap_policy import render_bundle
from cap_wire import (validate_request, validate_origin, sdk_config_material,
                      S3WireCandidate, activate_live)
from cap_witness import Halt, Witness, Reply, Counter
from datetime import datetime, timezone

def bundle():
    return render_bundle(account="000000000000",
        management_role_arn="arn:aws:iam::000000000000:role/managed/AccountFullAccessRole",
        management_role_id="AROA"+"A"*17,exercise_id="synthetic-wire",
        authority_epoch_sha256="a"*64,t0_epoch=1000000)

class WireTests(unittest.TestCase):
    def test_no_live_ingress(self):
        with self.assertRaises(Halt): S3WireCandidate(None,None,None,None)
        with self.assertRaises(Halt): activate_live()
    def test_single_attempt_config(self):
        self.assertEqual(sdk_config_material()["retries"]["total_max_attempts"],1)
        self.assertEqual(sdk_config_material()["region_name"],"eu-west-2")
    def test_exact_put_and_delete_boundary(self):
        b=bundle()
        w=Witness(b,{"coordinator":"a"*64,"supervisor":"b"*64},None,lambda a,p:True,
                  lambda:1000901,1000000,Counter())
        self.assertEqual(len(validate_request(b,"coordinator","s3","PutObject",
                       w.put_params(w.key("A","reservation"),w.body("A","reservation")))),64)
        with self.assertRaises(Halt):
            validate_request(b,"supervisor","s3","DeleteObject",{**w.common(),"Key":w.key("A","reservation")})
        with self.assertRaises(Halt):
            validate_request(b,"coordinator","s3","PutObject",{
               **w.put_params(w.key("P","reservation"),b"a"),
               "ObjectLockRetainUntilDate":datetime.fromtimestamp(b["retention_cutoff"]+1,timezone.utc)})
    def test_endpoint_guard(self):
        b=bundle()["bucket"]
        validate_origin("https://s3.eu-west-2.amazonaws.com/"+b+"/key","PUT",b,"PutObject")
        for url in ["https://s3.eu-west-1.amazonaws.com/"+b+"/key",
                    "https://s3.eu-west-2.amazonaws.com/other/key",
                    "https://someone@s3.eu-west-2.amazonaws.com/"+b]:
            with self.assertRaises(Halt): validate_origin(url,"PUT",b,"PutObject")

if __name__=="__main__":
    unittest.main()
