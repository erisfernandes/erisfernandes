import base64, io, json, math, pathlib, re, subprocess
from html import escape
from fontTools import subset
from fontTools.ttLib import TTFont

AQUI = pathlib.Path(__file__).parent
USER = "erisfernandes"

def gh(*a):
    return json.loads(subprocess.run(["gh", "api", *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout)

def fonte(nome, arq, letras):
    f = TTFont(AQUI / "fontes" / arq)
    s = subset.Subsetter()
    s.populate(text=letras)
    s.subset(f)
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    return f'@font-face{{font-family:"{nome}";src:url(data:font/woff2;base64,{base64.b64encode(buf.getvalue()).decode()}) format("woff2")}}'

repos = [r for r in gh(f"users/{USER}/repos?per_page=100&type=owner") if not r["fork"] and r["name"] != USER]
nomes = [r["name"] for r in repos]

versoes = {}
for r in nomes:
    for c in gh(f"repos/{USER}/{r}/commits?per_page=50"):
        v = re.search(r"(?<![\w.-])v?(\d+\.\d+\.\d+)\b", c["commit"]["message"].split("\n")[0])
        if v and (r, v[1]) not in versoes:
            versoes[(r, v[1])] = (c["commit"]["author"]["date"], c["sha"][:7])
commits, conta = [], {}
for d, r, sha, v in sorted(((d, r, sha, v) for (r, v), (d, sha) in versoes.items()), reverse=True):
    if conta.get(r, 0) < 3 and len(commits) < 5:
        conta[r] = conta.get(r, 0) + 1
        commits.append((d, r, sha, v))

cal = gh("graphql", "-f", f'query={{user(login:"{USER}"){{contributionsCollection{{contributionCalendar{{weeks{{contributionDays{{contributionCount}}}}}}}}}}}}')
dias = [d["contributionCount"] for w in cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
total = sum(dias[-182:])
if dias[-1] == 0:
    dias.pop()
seguidos = next((i for i, n in enumerate(reversed(dias)) if n == 0), len(dias))
hq = "{" + " ".join(f'r{i}:repository(owner:"{USER}",name:"{r}"){{defaultBranchRef{{target{{...on Commit{{history{{totalCount}}}}}}}}}}' for i, r in enumerate(nomes)) + "}"
ncom = sum(v["defaultBranchRef"]["target"]["history"]["totalCount"] for v in gh("graphql", "-f", "query=" + hq)["data"].values())
estrelas = sum(r["stargazers_count"] for r in repos)

L, CX, CY, R = 10, 230, 180, 110
cel = []
for gy in range(-11, 12):
    for gx in range(-11, 12):
        x, y = gx * L, gy * L
        d = math.hypot(x, y)
        if d > R:
            continue
        luz = max(0.0, 1 - math.hypot(x + 50, y + 50) / (R * 1.6))
        cratera = math.hypot(x - 40, y - 30) < 26 or math.hypot(x + 50, y + 40) < 14 or math.hypot(x + 20, y - 70) < 18
        a = 0.18 + 0.82 * luz * (0.55 if cratera else 1)
        cel.append(f'<rect class="p{int(d / R * 9)}" x="{CX + x - L/2 + 1:.0f}" y="{CY + y - L/2 + 1:.0f}" fill-opacity="{a:.2f}"/>')

pix = "".join(f'<rect x="{-11 + i*12}" y="{-11 + j*12}" width="10" height="10" fill="#9DB0BF" fill-opacity="{0.9 - (i+j)*0.25:.2f}"/>'
              for i in range(2) for j in range(2))
orb = f"M{CX+170} {CY}A170 40 0 0 0 {CX-170} {CY}A170 40 0 0 0 {CX+170} {CY}"
def lua(vis):
    return (f'<g transform="rotate(-14 {CX} {CY})"><g>{pix}<animateMotion dur="10s" repeatCount="indefinite" path="{orb}"/>'
            f'<animate attributeName="opacity" values="{vis}" keyTimes="0;0.5" dur="10s" calcMode="discrete" repeatCount="indefinite"/></g></g>')

CMD = "git log --oneline --all"
CH = 18 * 0.612
X0 = 480 + (len(USER) + 5) * CH
log = "".join(f'<g class="l" style="animation-delay:{2.6 + k*0.3:.2f}s"><text x="480" y="{104 + k*40}">'
              f'<tspan>{sha}</tspan><tspan x="585" fill="#17B3A3">{escape(r)}</tspan><tspan x="765" fill="#E9EEEA">v{v}</tspan></text></g>'
              for k, (_, r, sha, v) in enumerate(commits))

col = [(f"{total:,}", "contributions this semester", "#17B3A3"), (f"{ncom:,}", "commits", "#E9EEEA"),
       (str(estrelas), "stars", "#E9EEEA"), (str(seguidos), "day streak", "#E9EEEA")]
numeros = "".join(f'<text x="{x}" y="356" class="n" style="fill:{c}">{v}</text><text x="{x}" y="384" class="r">{t}</text>'
                  for x, (v, t, c) in zip([480, 775, 890, 990], col))

corpo = f'''<rect width="1200" height="420" fill="#0A1724"/>
<ellipse cx="{CX}" cy="{CY}" rx="170" ry="40" transform="rotate(-14 {CX} {CY})" fill="none" stroke="#9DB0BF" stroke-opacity=".35" stroke-dasharray="2 6"/>
{lua("1;0")}<circle cx="{CX}" cy="{CY}" r="{R + 6}" fill="#0A1724"/><g fill="#17B3A3">{"".join(cel)}</g>{lua("0;1")}
<text x="{CX}" y="356" text-anchor="middle" class="n" style="fill:#E9EEEA">2,326 KM</text>
<text x="{CX}" y="384" text-anchor="middle" class="r">planet Eris</text>
<text x="480" y="50"><tspan fill="#17B3A3">~/{USER}</tspan> $ </text>
<clipPath id="dig"><rect class="dig" x="{X0}" y="20" height="40"/></clipPath>
<text x="{X0}" y="50" clip-path="url(#dig)" fill="#E9EEEA">{CMD}</text>
<rect class="cur" x="{X0 + 4}" y="34" width="10" height="20" fill="#E9EEEA"/>
{log}{numeros}'''

texto = re.sub(r"<[^>]+>", "", corpo)
bebas = "".join(re.findall(r'class="n"[^>]*>([^<]*)<', corpo))
css = f"""{fonte("Bebas", "bebas-neue.woff2", bebas)}{fonte("Mono", "space-mono.woff2", texto)}
text{{font-family:"Mono",monospace;font-size:18px;fill:#9DB0BF;white-space:pre}}
.n{{font-family:"Bebas",Impact,sans-serif;font-size:46px;letter-spacing:1px}}.r{{font-size:16px}}
rect[class^=p]{{width:8px;height:8px;animation:p 12s infinite backwards}}{"".join(f".p{i}{{{{animation-delay:{i/10:.1f}s}}}}" for i in range(10))}@keyframes p{{0%{{opacity:0}}6%,92%{{opacity:1}}100%{{opacity:0}}}}
.l{{animation:l 12s infinite backwards}}@keyframes l{{0%{{opacity:0;transform:translateX(-8px)}}4%,92%{{opacity:1;transform:none}}100%{{opacity:0}}}}
.dig{{animation:d 12s steps({len(CMD)}) infinite}}@keyframes d{{0%{{width:0}}16%,100%{{width:{len(CMD) * CH:.0f}px}}}}
.cur{{animation:m 12s steps({len(CMD)}) infinite,c 1s steps(1) infinite}}@keyframes m{{0%{{transform:none}}16%,100%{{transform:translateX({len(CMD) * CH:.0f}px)}}}}@keyframes c{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{rect,.l,.cur{{animation:none!important}}.dig{{width:{len(CMD) * CH:.0f}px}}.cur{{transform:translateX({len(CMD) * CH:.0f}px)}}}}"""

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 420" width="1200" height="420" role="img" '
       f'aria-label="Eris Fernandes: pixel planet Eris, latest releases of public repositories and {total:,} contributions this semester">'
       f'<style>{css}</style>{corpo}</svg>')
(AQUI / "terminal.svg").write_text(svg, encoding="utf-8")
claro = {"#0A1724": "#FBFCFA", "#E9EEEA": "#0A1724", "#9DB0BF": "#4A6072", "#17B3A3": "#0E7F74"}
(AQUI / "terminal-claro.svg").write_text(re.sub("|".join(claro), lambda m: claro[m[0]], svg), encoding="utf-8")
print(len(svg) // 1024, "KB,", len(commits), "versoes")
