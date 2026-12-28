"""Generate a network-free, replayable German comparison from local result files."""

import argparse
import base64
import hashlib
import json
import statistics
from pathlib import Path

import chess
import chess.svg

from .chess_evidence import Move, play, position


def build(records, refs):
    images = []
    lookup = {}
    panels = []
    md = [
        "# Schach · Fragen, Antworten und Varianten",
        "Englische Zugnotation. Alle Bewertungen aus Sicht der fragenden Seite. Die Zusatzregel stammt aus der früheren Motivstudie.",
    ]

    def diagram(b, arrows, orient):
        key = (
            b.fen(),
            b.peek() if b.move_stack else None,
            tuple(map(tuple, arrows)),
            orient,
        )
        if key not in lookup:
            svg = chess.svg.board(
                b,
                size=560,
                orientation=orient,
                lastmove=key[1],
                arrows=[
                    chess.svg.Arrow(
                        chess.parse_square(a), chess.parse_square(t), color="#ad321adc"
                    )
                    for a, t in arrows
                ],
                colors={
                    "square light": "#f2e7d0",
                    "square dark": "#91ac98",
                    "margin": "#203f39",
                    "coord": "#fffffa",
                    "square light lastmove": "#f6d877",
                    "square dark lastmove": "#e7bd53",
                },
            )
            lookup[key] = len(images)
            images.append(
                "data:image/svg+xml;base64,"
                + base64.b64encode(svg.encode()).decode("ascii")
            )
        return lookup[key]

    for row in records:
        case = row["case"]
        b, m, u = position(case)
        if (
            b.fen() != row["fen"]
            or b.san(m) != row["focus"]
            or b.san(u) != row["alternative"]
        ):
            raise ValueError("Result and position differ")
        ident = case["id"]
        coach = refs.get(ident)
        if refs and (
            not coach
            or coach["fen"] != row["fen"]
            or coach["move"] != row["focus"]
            or coach["question"] != case["question"]
        ):
            raise ValueError("Reference belongs to a different question")
        question = case["question"]
        answer = row["facts"]
        variants = []
        initial = diagram(b, [], b.turn)
        if not row["enriched"]["detail"].startswith(answer["detail"]):
            raise ValueError("The supplement replaced part of the explanation")
        supplement = row["enriched"]["detail"][len(answer["detail"]) :].strip()
        moves = chess.Board().variation_san(b.move_stack) if b.move_stack else b.fen()
        md += [
            f"## {ident} · {question}",
            f"`{moves}`",
            "### Prototyp",
            answer["summary"],
            answer["detail"],
        ]
        if answer["quiz"]:
            md += [f"**{answer['quiz']}**", answer["solution"]]
        md += [
            "### Zusätzlicher Motivbefund",
            supplement or "Keine Ergänzung. Beide Antworten sind identisch.",
            "### Geprüfte Beispiele",
        ]
        for line in row["lines"]:
            seq = [Move.from_uci(x) for x in line["moves"]]
            pos = b.copy()
            frames = [initial]
            labels = ["Start"]
            for i, move in enumerate(seq):
                label = (
                    f"{pos.fullmove_number}{'.' if pos.turn else '…'}{pos.san(move)}"
                )
                pos = play(pos, move)
                frames.append(
                    diagram(pos, line["arrows"] if i == len(seq) - 1 else [], b.turn)
                )
                labels.append(label)
            if pos.fen() != line["fen"] or b.variation_san(seq) != line["san"]:
                raise ValueError("Corrupt variation")
            md.append(f"- {line['title']} · `{line['san']}`")
            variants.append(
                {"title": line["title"], "frames": frames, "labels": labels}
            )
        if coach:
            md += [
                "### Chess Opening Coach · Regelantwort",
                coach["summary"],
                coach["details"],
            ]
            for section in coach["explanation_sections"]:
                md += [f"**{section['title']}**", section["text"]]
        md += [
            "### Einzelprüfungen",
            "| Vorgabe | Knoten | Tiefe | cp | Hauptvariante |\n|---|---:|---:|---:|---|",
        ]
        for info in row["searches"]:
            prefix = [Move.from_uci(s) for s in info["prefix"]]
            pos = play(b, *prefix)
            pv = [Move.from_uci(s) for s in info["pv"]]
            play(pos, *pv)
            if (
                pos.fen() != info["fen"]
                or pos.variation_san(pv) != info["san"]
                or (info["forced"] and info["forced"] != info["pv"][0])
            ):
                raise ValueError("Inconsistent engine record")
            restriction = b.variation_san(prefix) or pos.san(pv[0])
            cp = info["cp"] if info["cp"] is not None else f"Matt {info['mate']}"
            md.append(
                f"| {restriction} | {info['nodes']} | {info['depth']} | {cp} | {info['san']} |"
            )
        panels.append(
            {
                "id": ident,
                "question": question,
                "answer": answer,
                "extra": supplement,
                "moves": moves,
                "coach": [coach["summary"], coach["details"]] if coach else None,
                "main": row["focus"],
                "other": row["alternative"],
                "variants": variants,
            }
        )
    data = json.dumps({"images": images, "panels": panels}, ensure_ascii=False).replace(
        "<", "\\u003c"
    )
    policy = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    page = (
        HTML.replace("SCRIPT_HASH", policy)
        .replace("SCRIPT_BODY", SCRIPT)
        .replace("CHESS_DATA", data)
    )
    return page, "\n\n".join(md).replace("\n\n- ", "\n- ").replace(
        "|\n\n|", "|\n|"
    ) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--coach", type=Path)
    args = parser.parse_args()

    def read(folder):
        return [json.loads(p.read_text()) for p in sorted(folder.glob("[0-9]*.json"))]

    rows = read(args.run)
    refs = read(args.coach) if args.coach else []
    if not rows or (args.coach and len(rows) != len(refs)):
        parser.error("Incomplete collection")
    page, md = build(rows, {r["id"]: r for r in refs})
    for name, value in [("Brett.html", page), ("Antworten.md", md)]:
        (args.run / name).write_text(value)
    print(
        "Validated",
        len(rows),
        "cases,",
        sum(len(r["lines"]) for r in rows),
        "lines,",
        sum(len(r["searches"]) for r in rows),
        "searches,",
        sum(r["facts"] != r["enriched"] for r in rows),
        "supplements",
    )
    for group in [rows, refs]:
        if group:
            print("Seconds", statistics.median(r["seconds"] for r in group))


SCRIPT = """'use strict';
const byId=id=>document.getElementById(id);
const {images,panels}=JSON.parse(byId('data').textContent);
let index=0,variant=0,step=0;
function buttons(id,labels,current,handle){
 const box=byId(id);
 const restore=box.contains(document.activeElement);
 box.replaceChildren(...labels.map((label,i)=>{
   let button=document.createElement('button');
   button.textContent=label;
   button.setAttribute('aria-pressed',String(i===current));
   button.onclick=()=>handle(i);
   return button;
 }));
 if(restore)box.children[current]?.focus({preventScroll:true});
}
function render(){
 const p=panels[index],v=p.variants[variant];
 buttons('steps',v.labels,step,i=>{step=i;render();});
 byId('board').src=images[v.frames[step]];
 byId('board').alt=p.question+' · '+v.labels.slice(0,step+1).join(' ');
 byId('prev').disabled=step===0;
 byId('next').disabled=step===v.frames.length-1;
 byId('counter').textContent=step===0?'Ausgangsstellung':v.labels[step]+' · '+step+' von '+(v.frames.length-1);
}
function choose(i,end=true){
 variant=i;
 const p=panels[index];
 step=end?p.variants[i].frames.length-1:0;
 buttons('variations',p.variants.map(x=>x.title),i,n=>{
  choose(n);
  if(window.matchMedia('(max-width:750px)').matches)byId('board').scrollIntoView({block:'start'});
 });
 render();
}
function lesson(n){
 index=n;
 const p=panels[n];
 buttons('lessons',panels.map(x=>x.id+' · '+x.main+' / '+x.other),n,lesson);
 byId('question').textContent=p.question;
 for (let k of ['summary','detail','quiz','solution'])byId(k).textContent=p.answer[k]||'';
 byId('test').hidden=!p.answer.quiz;
 byId('extra').textContent=p.extra||'Keine Ergänzung. Der Wortlaut bleibt gleich.';
 byId('reference').hidden=!p.coach;
 byId('coach1').textContent=p.coach?.[0]||'';
 byId('coach2').textContent=p.coach?.[1]||'';
 byId('moves').textContent=p.moves;
 for(let d of document.querySelectorAll('details'))d.open=false;
 choose(0,false);
}
byId('next').onclick=()=>{step++;render()};
byId('prev').onclick=()=>{step--;render()};
document.addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
 if(e.key==='ArrowRight')byId('next').click();
 if(e.key==='ArrowLeft')byId('prev').click();
});
lesson(0);"""

HTML = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-SCRIPT_HASH'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Warum dieser Zug? · Schachwerkstatt</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:24px 3vw 35px;max-width:1220px;color:#163d34;background:#faf9f4;font:16px/1.49 system-ui,sans-serif}
header,footer,.row{display:flex;justify-content:space-between;align-items:center;gap:12px}
header{margin-bottom:15px}header strong,small{font-size:12px;letter-spacing:.11em;text-transform:uppercase;font-weight:730}
header span,footer{font-size:13px;color:#4f6c63}h1{font:500 clamp(26px,3vw,39px)/1.13 Georgia,serif;letter-spacing:-.03em;margin:22px 0}
.grid{display:grid;grid-template-columns:minmax(0,46%) minmax(0,1fr);gap:4%}.board{align-self:start;position:sticky;top:10px}
img{display:block;width:100%;margin-bottom:10px;border-radius:10px;aspect-ratio:1/1}
nav{display:flex;gap:6px;flex-wrap:wrap}
button,summary{font:600 14px/1.35 system-ui;color:#184d41;cursor:pointer}button{padding:8px 11px;background:white;border:1px solid #b2cabc;border-radius:7px}
button:hover,summary:hover{background:#e8f1eb}button[aria-pressed=true]{color:white;background:#185742;border-color:#185742}
button:disabled{opacity:.42;cursor:default}#steps button{padding:5px 8px}#steps{margin-top:11px}
#counter{font-size:14px;font-weight:650}summary{padding:12px 0}details{border-bottom:1px solid #c8d7ce}
p{margin:8px 0 15px;overflow-wrap:anywhere}#summary{font-size:20px;line-height:1.35;font-weight:640;margin:7px 0 10px}
#test{background:#e4efe5;border-radius:9px;padding:13px 15px;margin-top:18px}#test p{margin:4px 0}#test details{border:none}#test summary{padding:6px 0}
#variations{margin:7px 0}#variations button{font-size:13px;text-align:left}#moves{font:14px/1.55 ui-monospace,monospace}
footer{border-top:1px solid #c8d7ce;margin-top:24px;padding-top:12px}
@media(max-width:750px){body{padding:14px}.grid{grid-template-columns:minmax(0,1fr);gap:20px}.board{position:static}img{max-width:435px;margin:0 auto 10px}header span{display:none}button{padding:6px 8px;font-size:13px}h1{margin:16px 0}footer{display:block}}
</style></head>
<body><header><strong>Schachwerkstatt · 03</strong><span>Lokaler Prototyp · Stockfish und Brettregeln</span></header>
<nav id="lessons" aria-label="Stellung"></nav><h1 id="question"></h1>
<div class="grid"><section class="board"><img id="board" alt="Schachbrett">
<div class="row"><button id="prev">← Zurück</button><span id="counter" aria-live="polite"></span><button id="next">Weiter →</button></div>
<nav id="steps" aria-label="Zugfolge"></nav><details><summary>Bisherige Partie</summary><p id="moves"></p></details></section>
<main><small>Erklärung</small><p id="summary"></p><p id="detail"></p>
<small>Am Brett zeigen</small><nav id="variations" aria-label="Beispielvariante"></nav>
<div id="test"><small>Zum Mitdenken</small><p id="quiz"></p><details><summary>Antwort anzeigen</summary><p id="solution"></p></details></div>
<details><summary>Was ergänzt BinProp?</summary><p id="extra"></p></details>
<details id="reference"><summary>So antwortet der bisherige Coach ohne Sprachmodell</summary><p id="coach1"></p><p id="coach2"></p></details></main></div>
<footer>Die Pfeile zeigen Ideen. Wähle eine Variante und gehe mit ← und → durch die Züge. Englische Notation mit N für Springer, B für Läufer und R für Turm. Brett mit python-chess, Figuren von Cburnett (CC BY-SA 3.0).</footer>
<script type="application/json" id="data">CHESS_DATA</script><script>SCRIPT_BODY</script></body></html>"""


if __name__ == "__main__":
    main()
