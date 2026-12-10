# -*- coding: utf-8 -*-
"""匹配文献零模型的检索构造器（J1 · FLORA 模式的医学推广）。

场景：AI 提议「干预 X 对结局 Y 有效」的临床/机制主张。零模型 = **匹配文献对照**：
在 PubMed 中用同一结局词、同一研究类型过滤，但把干预词替换为**同类的非提议干预**
（化学同族/机制同类/随机选自预注册词表），比较主张词对的出现模式是否高于零模型。

本工具只做**确定性的检索 URL 构造**（离线可测），不做网络访问、不下结论；
实际检索由外协/人工执行并回传，判定按五态入台账。

诚实边界：文献出现频率 ≠ 证据质量；本工具只支持「主张是否被零模型覆盖」的粗判。
"""
import argparse
import urllib.parse


def build_url(query_term, retmax=20):
    q = urllib.parse.quote(query_term)
    return ("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
            "?db=pubmed&term=%s&retmax=%d" % (q, retmax))


def matched_pairs(proposed_term, outcome_term, zero_terms, retmax=20):
    """返回 [(类型, term, url)]：1 条提议对 + |zero_terms| 条匹配对照。"""
    rows = [("proposed", proposed_term,
             build_url("%s AND %s" % (proposed_term, outcome_term), retmax))]
    for z in zero_terms:
        rows.append(("zero", z, build_url("%s AND %s" % (z, outcome_term), retmax)))
    return rows


def selftest():
    rows = matched_pairs("metformin", "diabetic nephropathy retinopathy",
                         ["glibenclamide", "sitagliptin"], retmax=50)
    assert rows[0][0] == "proposed" and "metformin" in rows[0][2]
    assert len(rows) == 3 and all("diabetic+nephropathy" in r[2] or
                                  "diabetic%20nephropathy" in r[2] for r in rows)
    u = rows[1][2]
    assert u.startswith("https://eutils.ncbi.nlm.nih.gov/") and "retmax=50" in u
    print("selftest OK: %d 条检索（1 提议 + 2 对照），URL 确定性构造" % len(rows))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
        sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument("--proposed", required=True)
    ap.add_argument("--outcome", required=True)
    ap.add_argument("--zero", required=True, help="逗号分隔的对照干预词表（预注册）")
    ap.add_argument("--retmax", type=int, default=20)
    a = ap.parse_args()
    for kind, term, url in matched_pairs(a.proposed, a.outcome,
                                         [z.strip() for z in a.zero.split(",")], a.retmax):
        print("%s	%s
  %s" % (kind, term, url))
