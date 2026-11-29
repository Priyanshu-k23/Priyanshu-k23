"""Render a public GitHub contribution calendar and a snake visiting its active dates."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

query = """query($login:String!) {
  user(login:$login) {
    followers { totalCount }
    repositories(privacy:PUBLIC, ownerAffiliations:[OWNER]) { totalCount }
    contributionsCollection { contributionCalendar {
      totalContributions weeks { contributionDays { weekday contributionCount date } }
    } }
  }
}"""
payload = {"query": query, "variables": {"login": os.environ["GITHUB_REPOSITORY_OWNER"]}}
request = Request("https://api.github.com/graphql", data=json.dumps(payload).encode(),
                  headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                           "Content-Type": "application/json"})
with urlopen(request, timeout=30) as response:
    user = json.load(response)["data"]["user"]
calendar = user["contributionsCollection"]["contributionCalendar"]
weeks = calendar["weeks"]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 245">',
       '<title>GitHub contributions over the last year</title>',
       '<rect width="900" height="245" rx="14" fill="#0c1a30"/>']
def label(x, y, value, size, color):
    svg.append(f'<text x="{x}" y="{y}" font-family="system-ui,sans-serif" font-size="{size}" fill="{color}">{value}</text>')

for x, value, caption in [(26, calendar["totalContributions"], "Yearly contributions"),
                          (345, user["repositories"]["totalCount"], "Public repositories"),
                          (663, user["followers"]["totalCount"], "Followers")]:
    label(x, 42, value, 30, "#effaff")
    label(x, 64, caption, 15, "#a2c3d5")
colors = ["#1c3047", "#165263", "#167b85", "#22a9ae", "#70e5df"]
active = []
for column, week in enumerate(weeks):
    for day in week["contributionDays"]:
        x, y = 26 + 16 * column, 83 + 16 * day["weekday"]
        count = day["contributionCount"]
        color = colors[min(4, count.bit_length())]
        svg.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{color}"><title>{day["date"]}: {count} contributions</title></rect>')
        if count:
            active.append((x+6, y+6))
if len(active) > 1:
    # Visit active days chronologically, turning at grid intersections.
    points = [active[0]]
    for x, y in active[1:]:
        points.extend([(x, points[-1][1]), (x, y)])
    route = "M" + " L".join(f"{x},{y}" for x, y in points)
    svg.append('<style>@media(prefers-reduced-motion:reduce){.snake{display:none}}</style><g class="snake">')
    for segment in range(5, -1, -1):
        color = "#e7ffff" if segment == 0 else "#41cdd2"
        svg.append(f'<circle cx="0" cy="0" r="{5-segment*.35}" fill="{color}"><animateMotion path="{route}" dur="28s" begin="{-28+segment*.08}s" repeatCount="indefinite"/></circle>')
    svg.append('</g>')
label(26, 225, weeks[0]["contributionDays"][0]["date"], 14, "#a2c3d5")
label(785, 225, weeks[-1]["contributionDays"][-1]["date"], 14, "#a2c3d5")
svg.append('</svg>')
Path("activity.svg").write_text("\n".join(svg) + "\n")
