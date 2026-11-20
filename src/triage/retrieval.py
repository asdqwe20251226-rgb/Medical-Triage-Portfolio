"""Local FAISS fallback over upstream relation backup; no model downloads.
Hash character bigrams are lexical features, NOT BGE semantic embeddings.
"""
import hashlib
import json
import re
import time
from collections import defaultdict
from pathlib import Path
import faiss
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
REL = 'data/knowledge_graph/relations.json.bak-20260807-cloud'

def grams(text):
    text = ''.join(re.findall(r'[\w\u4e00-\u9fff]', text.lower()))
    return {text[i:i+2] for i in range(len(text)-1)}

def vector(text):
    out = np.zeros(2048, dtype='float32')
    for g in grams(text):
        out[int.from_bytes(hashlib.sha256(g.encode()).digest()[:4], 'little') % len(out)] += 1
    norm = np.linalg.norm(out)
    return out / norm if norm else out

class LocalRetriever:
    def __init__(self):
        relations = json.loads((ROOT / REL).read_text())['relations']
        symptoms, depts = defaultdict(list), defaultdict(list)
        offsets = defaultdict(list)
        for i, row in enumerate(relations):
            d = row['data']; disease = d.get('disease_name')
            if row['type'] == 'HAS_SYMPTOM': symptoms[disease].append(d['symptom_name'])
            if row['type'] == 'BELONGS_TO_DEPARTMENT': depts[disease].append(d['department_name'])
            offsets[disease].append(i)
        self.docs = []
        for disease, departments in depts.items():
            self.docs.append(dict(id=f'kg:{disease}', title=disease, symptoms=symptoms[disease], departments=departments,
                text=f'{disease}；相关症状：{"、".join(symptoms[disease])}；关联科室：{"、".join(departments)}',
                source=REL, relation_rows=offsets[disease], trust='upstream_unverified'))
        self.index = faiss.IndexFlatIP(2048)
        self.index.add(np.stack([vector(d['text']) for d in self.docs]))

    def search(self, query, version='v1', k=3):
        start = time.perf_counter()
        scores, ids = self.index.search(vector(query)[None,:], min(30, len(self.docs)))
        hits = []
        candidates = {int(idx): float(score) for score, idx in zip(scores[0], ids[0])}
        if version in ('v1','v2'):
            for idx, doc in enumerate(self.docs):
                if any(len(a)>=2 and a in query for a in [doc['title'], *doc['symptoms'], *doc['departments']]):
                    candidates[idx] = max(candidates.get(idx, 0), float(vector(query) @ vector(doc['text'])))
        for idx, score in candidates.items():
            doc = self.docs[int(idx)]
            # V1 single change: evidence relevance gate. Reject hash collisions and
            # vague partial matches without a complete entity/symptom/department.
            anchors = [doc['title'], *doc['symptoms'], *doc['departments']]
            relevant = any(len(a) >= 2 and a in query for a in anchors)
            if (version == 'v0' and score >= .08) or (version in ('v1','v2') and relevant):
                hits.append({**doc, 'score': round(float(score),4)})
        if version in ('v1','v2'):
            # One hybrid ranking change: full names/symptoms boost lexical vector candidates.
            hits.sort(key=lambda d: (100 * (d['title'] in query) + sum(len(s) for s in d['symptoms'] if len(s)>=2 and s in query) + d['score']), reverse=True)
        return hits[:k], (time.perf_counter()-start)*1000

    @staticmethod
    def select_evidence(hits, version, knowledge=False):
        """Phase2 single intervention: department decisions use only primary evidence.
        Keep the retrieval candidate pool unchanged for a controlled comparison.
        """
        return hits[:1] if version == 'v2' and not knowledge else hits
