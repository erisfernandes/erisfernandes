"""Gera terminal.svg: planeta em pixel + git log real dos repositorios publicos.
Precisa do gh logado. Uso: python terminal.py [pasta das fontes] (padrao: fontes/ ao lado do script)"""
import base64, json, math, subprocess, sys, pathlib
from html import escape

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
EXTRA, CLARO = "--extra" in sys.argv, "--claro" in sys.argv  # dados a mais / tema claro
F = pathlib.Path(ARGS[0]) if ARGS else pathlib.Path(__file__).with_name("fontes")
def gh(*a):
    return json.loads(subprocess.run(["gh", "api", *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
def fonte(nome, arq):
    b = base64.b64encode((F / arq).read_bytes()).decode()
    return f'@font-face{{font-family:"{nome}";src:url(data:font/woff2;base64,{b}) format("woff2")}}'

lista = [r for r in gh("users/erisfernandes/repos?per_page=100&type=owner")
         if not r["fork"] and not r["private"] and r["name"] != "erisfernandes"]
repos = [r["name"] for r in gh("users/erisfernandes/repos?per_page=100&type=owner")
         if not r["fork"] and not r["private"] and r["name"] != "erisfernandes"]
commits = sorted(((c["commit"]["author"]["date"], r, c["sha"][:7], c["commit"]["message"].split("\n")[0])
                  for r in repos for c in gh(f"repos/erisfernandes/{r}/commits?per_page=3")), reverse=True)[:6 if EXTRA else 7]
q = '{user(login:"erisfernandes"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}'
cal = gh("graphql", "-f", "query=" + q)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
semestre = cal["weeks"][-26:]  # 26 semanas = ultimo semestre
total = f'{sum(d["contributionCount"] for w in semestre for d in w["contributionDays"]):,}'.replace(",", ".")

# planeta em pixel: celulas de 12 px num circulo, luz vindo de cima a esquerda
L, CX, CY, R = 10, 230, 180, 110
cel = []
for gy in range(-11, 12):
    for gx in range(-11, 12):
        x, y = gx * L, gy * L
        d = math.hypot(x, y)
        if d > R: continue
        luz = max(0.0, 1 - math.hypot(x + 50, y + 50) / (R * 1.6))
        cratera = math.hypot(x - 40, y - 30) < 26 or math.hypot(x + 50, y + 40) < 14 or math.hypot(x + 20, y - 70) < 18
        cel.append((d, x, y, 0.18 + 0.82 * luz * (0.55 if cratera else 1)))
cel.sort()
cel = [f'<rect class="p" x="{CX + x - L/2 + 1:.0f}" y="{CY + y - L/2 + 1:.0f}" width="{L-2}" height="{L-2}" '
       f'fill="#17B3A3" fill-opacity="{min(a, 1):.2f}" style="animation-delay:{d / R * 0.9:.2f}s"/>'
       for k, (d, x, y, a) in enumerate(cel)]
# lua Disnomia: anda na orbita; metade de cima passa atras do planeta, a de baixo na frente
pix = "".join(f'<rect x="{-11 + i*12}" y="{-11 + j*12}" width="10" height="10" fill="#9DB0BF" fill-opacity="{0.9 - (i+j)*0.25:.2f}"/>'
              for i in range(2) for j in range(2))
orb = f"M{CX+170} {CY}A170 40 0 0 0 {CX-170} {CY}A170 40 0 0 0 {CX+170} {CY}"
def lua(vis):
    return (f'<g transform="rotate(-14 {CX} {CY})"><g>{pix}<animateMotion dur="10s" repeatCount="indefinite" path="{orb}"/>'
            f'<animate attributeName="opacity" values="{vis}" keyTimes="0;0.5" dur="10s" calcMode="discrete" repeatCount="indefinite"/></g></g>')

# git log: uma linha por commit, entram uma a uma
log = []
for k, (data, repo, sha, msg) in enumerate(commits):
    msg = msg if len(msg) <= 52 else msg[:51] + "…"
    y = 150 + k * 28
    log.append(f'<g class="l" style="animation-delay:{1.2 + k*0.35:.2f}s">'
               f'<circle cx="452" cy="{y-5}" r="4" fill="#0A1724" stroke="#17B3A3" stroke-width="2"/>'
               f'<text x="470" y="{y}"><tspan fill="#9DB0BF">{sha}</tspan>  <tspan fill="#17B3A3">{escape(repo)}</tspan>  '
               f'<tspan fill="#E9EEEA">{escape(msg)}</tspan></text></g>')
# tira de contribuicoes das ultimas semanas, em amarelo
sem = list(semestre)
while sem and not any(d["contributionCount"] for d in sem[0]["contributionDays"]):
    sem.pop(0)  # sem as semanas vazias do comeco
maior = max(d["contributionCount"] for w in sem for d in w["contributionDays"]) or 1
tira = "".join(f'<rect x="{470 + i*16}" y="{392 if EXTRA else 370}" width="13" height="13" rx="2" '
               + ('fill="#152C44"' if not n else f'fill="#FFDF3D" fill-opacity="{0.3 + 0.7*min(n/maior*2,1):.2f}"') + '/>'
               for i, w in enumerate(sem) for n in [sum(d["contributionCount"] for d in w["contributionDays"])])

css = f"""{fonte("Bebas","bebas-neue.woff2")}{fonte("Mono","space-mono.woff2")}
text{{font-family:"Mono",monospace;font-size:14px;fill:#9DB0BF;white-space:pre}}
.p{{animation:p 12s infinite backwards}}
@keyframes p{{0%{{opacity:0}}6%,92%{{opacity:1}}100%{{opacity:0}}}}
.l{{animation:l 12s infinite backwards}}
@keyframes l{{0%{{opacity:0;transform:translateX(-8px)}}4%,92%{{opacity:1;transform:none}}100%{{opacity:0}}}}
.cur{{animation:c 1s steps(1) infinite}}@keyframes c{{50%{{opacity:0}}}}

@media (prefers-reduced-motion:reduce){{.p,.l,.cur{{animation:none}}}}"""

extra = ""
if EXTRA:  # so dados publicos: repositorios publicos e o grafico de contribuicoes
    hq = "{" + " ".join(f'r{i}:repository(owner:"erisfernandes",name:"{r}"){{defaultBranchRef{{target{{...on Commit{{history{{totalCount}}}}}}}}}}'
                        for i, r in enumerate(repos)) + "}"
    ncom = sum(v["defaultBranchRef"]["target"]["history"]["totalCount"] for v in gh("graphql", "-f", "query=" + hq)["data"].values())
    estrelas = sum(r["stargazers_count"] for r in lista)
    dias = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    if dias and dias[-1] == 0: dias.pop()  # hoje ainda pode nao ter contribuicao
    seguidos = 0
    while dias and dias.pop() > 0: seguidos += 1
    num = lambda v: f'<tspan fill="#E9EEEA">{f"{v:,}".replace(",", ".") if isinstance(v, int) else v}</tspan>'
    col = [(total, "contribuições no semestre", "#FFDF3D"), (f"{ncom:,}".replace(",", "."), "commits", "#E9EEEA"),
           (str(estrelas), "estrelas", "#E9EEEA"), (str(seguidos), "dias seguidos", "#E9EEEA"), (str(len(repos)), "repositórios", "#E9EEEA")]
    xs = [470, 690, 790, 890, 1010]
    extra = "".join(f'<text x="{x}" y="352" style="font-family:Bebas;font-size:38px;fill:{c};letter-spacing:1px">{v}</text>'
                    f'<text x="{x}" y="374" style="font-size:12px">{r}</text>' for x, (v, r, c) in zip(xs, col))

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 420" width="1200" height="420" role="img" aria-label="ERIS: os últimos commits dos repositórios públicos e {total} contribuições no último semestre">
<style>{css}</style>
<rect width="1200" height="420" fill="#0A1724"/>
<ellipse cx="{CX}" cy="{CY}" rx="170" ry="40" transform="rotate(-14 {CX} {CY})" fill="none" stroke="#9DB0BF" stroke-opacity=".35" stroke-dasharray="2 6"/>
{lua("1;0")}
<circle cx="{CX}" cy="{CY}" r="{R + 6}" fill="#0A1724"/><g>{"".join(cel)}</g>
{lua("0;1")}
<text x="{CX}" y="352" text-anchor="middle" style="font-family:Bebas;font-size:38px;fill:#E9EEEA;letter-spacing:1px">2.326 KM</text>
<text x="{CX}" y="374" text-anchor="middle" style="font-size:12px">planeta Eris</text>
<text x="440" y="70" style="font-family:Bebas;font-size:64px;fill:#17B3A3;letter-spacing:3px">ERIS</text>
<text x="440" y="110"><tspan fill="#17B3A3">~/erisfernandes</tspan> $ git log --oneline --all<tspan class="cur" fill="#E9EEEA"> █</tspan></text>
<path d="M452 145V{150 + (len(commits)-1)*28 - 5}" stroke="#17B3A3" stroke-width="2" stroke-opacity=".5"/>
{"".join(log)}
{extra or f'<text x="470" y="358"><tspan fill="#FFDF3D">{total}</tspan> contribuições no último semestre     {len(repos)} repositórios públicos</text>' + tira}
</svg>'''
if CLARO:  # troca a paleta escura pela clara, cor a cor
    for esc, cla in {"#0A1724": "#FBFCFA", "#E9EEEA": "#0A1724", "#9DB0BF": "#4A6072", "#17B3A3": "#0E7F74",
                     "#152C44": "#E3EAEE", "#FFDF3D": "#D9A800"}.items():
        svg = svg.replace(esc, cla)
nome = "terminal" + ("-extra" if EXTRA else "") + ("-claro" if CLARO else "")
pathlib.Path(__file__).with_name(nome + ".svg").write_text(svg, encoding="utf-8")
print(len(svg) // 1024, "KB,", len(commits), "commits")
