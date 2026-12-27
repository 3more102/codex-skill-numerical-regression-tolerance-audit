import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/".agents/skills/numerical-regression-tolerance-audit/scripts/audit.py"


def expected(key="a",value=10,atol=0,rtol=0):
    return {"key":key,"value":value,"absolute_tolerance":atol,"relative_tolerance":rtol}


def observed(key="a",value=10):
    return {"key":key,"value":value}


def evidence(e=None,o=None):
    return {"schema_version":1,"expected":e if e is not None else [expected()],"observed":o if o is not None else [observed()]}


class Tests(unittest.TestCase):
    def invoke(self,data,comparable=True,raw=False):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"evidence.json"
            path.write_text(data if raw else json.dumps(data),encoding="utf-8")
            original=path.read_bytes()
            result=subprocess.run([sys.executable,str(CLI),str(path)]+(["--comparable"] if comparable else []),
                                  capture_output=True,text=True,timeout=10)
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(result.stderr,"")
            return result.returncode,json.loads(result.stdout),result.stdout

    def invalid(self,data,raw=False):
        code,r,_=self.invoke(data,raw=raw)
        self.assertEqual(code,2)
        self.assertEqual(r["classification"],"invalid_input")
        self.assertNotIn("comparisons",r)

    def test_exact(self):
        code,r,_=self.invoke(evidence())
        self.assertEqual(code,0)
        self.assertEqual(r["pass_count"],1)
        self.assertEqual(r["comparisons"][0]["absolute_error"],"0")

    def test_additive_boundary(self):
        code,r,_=self.invoke(evidence([expected(value=100,atol=1,rtol=.01)],[observed(value=102)]))
        self.assertEqual(code,0)
        self.assertEqual(r["comparisons"][0]["allowed_error"],"2")

    def test_beyond_boundary(self):
        code,r,_=self.invoke(evidence([expected(value=100,atol=1,rtol=.01)],[observed(value=102.000001)]))
        self.assertEqual(code,1)
        self.assertEqual(r["fail_count"],1)

    def test_zero_expected(self):
        code,r,_=self.invoke(evidence([expected(value=0,atol=.001,rtol=.9)],[observed(value=.001)]))
        self.assertEqual(code,0)
        self.assertEqual(r["comparisons"][0]["allowed_error"],"1/1000")

    def test_zero_expected_relative_only(self):
        self.assertEqual(self.invoke(evidence([expected(value=0,rtol=.1)],[observed(value=.000000001)]))[0],1)

    def test_negative_ref(self):
        code,r,_=self.invoke(evidence([expected(value=-10,rtol=.1)],[observed(value=-9)]))
        self.assertEqual(code,0)
        self.assertEqual(r["comparisons"][0]["allowed_error"],"1")

    def test_negative_observed(self):
        code,r,_=self.invoke(evidence([expected(value=1,atol=2)],[observed(value=-1)]))
        self.assertEqual(code,0)
        self.assertEqual(r["comparisons"][0]["absolute_error"],"2")

    def test_exact_decimal_boundary(self):
        code,r,_=self.invoke(evidence([expected(value=.1,atol=.2)],[observed(value=.3)]))
        self.assertEqual(code,0)
        self.assertEqual(r["comparisons"][0]["absolute_error"],"1/5")

    def test_precision_beyond_float(self):
        raw='{"schema_version":1,"expected":[{"key":"a","value":0.10000000000000000000000000000001,"absolute_tolerance":0,"relative_tolerance":0}],"observed":[{"key":"a","value":0.1}]}'
        self.assertEqual(self.invoke(raw,raw=True)[0],1)

    def test_large_integer_exact(self):
        code,r,_=self.invoke(evidence([expected(value=9007199254740993)],[observed(value=9007199254740992)]))
        self.assertEqual(code,1)
        self.assertEqual(r["comparisons"][0]["absolute_error"],"1")

    def test_missing(self):
        code,r,_=self.invoke(evidence(o=[]))
        self.assertEqual(code,1)
        self.assertEqual(r["missing_keys"],["a"])
        self.assertEqual(r["pass_count"],0)

    def test_extra(self):
        code,r,_=self.invoke(evidence(o=[observed(),observed("b")]))
        self.assertEqual(code,1)
        self.assertEqual(r["pass_count"],1)
        self.assertEqual(r["unexpected_keys"],["b"])

    def test_fail_plus_missing_and_extra(self):
        code,r,_=self.invoke(evidence([expected("a"),expected("b")],[observed("a",11),observed("c")]))
        self.assertEqual(code,1)
        self.assertEqual(r["fail_count"],1)
        self.assertEqual(r["missing_keys"],["b"])
        self.assertEqual(r["unexpected_keys"],["c"])

    def test_no_common(self):
        code,r,_=self.invoke(evidence(o=[observed("b")]))
        self.assertEqual(code,1)
        self.assertEqual(r["compared_count"],0)

    def test_not_comparable(self):
        code,r,_=self.invoke(evidence(),comparable=False)
        self.assertEqual(code,3)
        self.assertNotIn("comparisons",r)

    def test_duplicate_expected(self):
        self.invalid(evidence([expected(),expected()]))

    def test_duplicate_observed(self):
        self.invalid(evidence(o=[observed(),observed()]))

    def test_duplicate_json_key(self):
        self.invalid('{"schema_version":1,"schema_version":1}',raw=True)

    def test_missing_tolerance(self):
        x=expected();del x["relative_tolerance"];self.invalid(evidence([x]))

    def test_negative_atol(self):
        self.invalid(evidence([expected(atol=-1)]))

    def test_negative_rtol(self):
        self.invalid(evidence([expected(rtol=-.1)]))

    def test_bool_value(self):
        self.invalid(evidence([expected(value=True)]))

    def test_string_value(self):
        self.invalid(evidence(o=[observed(value="10")]))

    def test_bool_tolerance(self):
        self.invalid(evidence([expected(atol=False)]))

    def test_nan(self):
        self.invalid('{"schema_version":NaN}',raw=True)

    def test_infinity(self):
        self.invalid('{"schema_version":Infinity}',raw=True)

    def test_huge_exponent(self):
        self.invalid('{"schema_version":1e999}',raw=True)

    def test_huge_token(self):
        self.invalid('{"schema_version":'+'9'*101+'}',raw=True)

    def test_malformed(self):
        self.invalid('{"bad":',raw=True)

    def test_empty_expected(self):
        self.invalid(evidence(e=[]))

    def test_unsupported_schema(self):
        d=evidence();d["schema_version"]=1.0;self.invalid(d)

    def test_bool_schema(self):
        d=evidence();d["schema_version"]=True;self.invalid(d)

    def test_unknown_field(self):
        d=evidence();d["extra"]=1;self.invalid(d)

    def test_bad_key(self):
        self.invalid(evidence([expected(key="../a")]))

    def test_case_sensitive(self):
        code,r,_=self.invoke(evidence([expected("A")],[observed("a")]))
        self.assertEqual(code,1)
        self.assertEqual(r["missing_keys"],["A"])

    def test_input_bound(self):
        self.invalid(" "*1000001,raw=True)

    def test_record_bound(self):
        self.invalid(evidence([expected(str(i)) for i in range(5001)]))

    def test_order_invariant(self):
        e=[expected("a"),expected("b")];o=[observed("a"),observed("b")]
        self.assertEqual(self.invoke(evidence(e,o))[2],self.invoke(evidence(e[::-1],o[::-1]))[2])

    def test_sample(self):
        code,r,raw=self.invoke((ROOT/"examples/evidence.json").read_text(),raw=True)
        self.assertEqual(code,1)
        self.assertEqual(r["pass_count"],2)
        self.assertEqual(r["fail_count"],1)
        self.assertEqual(r["missing_keys"],["missing"])
        self.assertEqual(r["unexpected_keys"],["extra"])
        self.assertEqual(raw,(ROOT/"examples/report.json").read_text())


if __name__=="__main__":
    unittest.main()
