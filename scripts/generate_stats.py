import os, json, urllib.request, datetime, pathlib, html
def api(url, data=None):
    token = os.environ["GH_TOKEN"]
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers={"Authorization":"Bearer "+token,"User-Agent":"CyberGlass","Accept":"application/vnd.github+json","Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.load(response)
query = """query($login:String!,$cursor:String){user(login:$login){followers{totalCount} repositories(first:100,after:$cursor,privacy:PUBLIC,ownerAffiliations:[OWNER]){totalCount nodes{stargazerCount} pageInfo{hasNextPage endCursor}} contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""

def fetch_stats(owner, request=api):
    cursor = None
    seen = set()
    stars = 0
    while True:
        result = request("https://api.github.com/graphql", {"query": query, "variables": {"login": owner, "cursor": cursor}})
        if result.get("errors"):
            raise RuntimeError(result["errors"])
        user = (result.get("data") or {}).get("user")
        if user is None:
            raise RuntimeError("GitHub returned no user")
        repos = user["repositories"]
        stars += sum(x["stargazerCount"] for x in repos["nodes"])
        if not repos["pageInfo"]["hasNextPage"]:
            return user, stars
        cursor = repos["pageInfo"]["endCursor"]
        if not cursor or cursor in seen:
            raise RuntimeError("GitHub returned an invalid pagination cursor")
        seen.add(cursor)

def text(x,y,s,size=18,color="#dbeafe",anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-family="monospace">{html.escape(str(s))}</text>'
def panel(title,height,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{height}" viewBox="0 0 900 {height}"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#101b30"/><stop offset=".55" stop-color="#244766"/><stop offset="1" stop-color="#101827"/></linearGradient></defs><rect width="900" height="{height}" rx="20" fill="url(#g)"/><rect x="8" y="8" width="884" height="{height-16}" rx="15" fill="#dbeafe" fill-opacity=".035" stroke="#7dd3fc" stroke-opacity=".4"/><circle cx="28" cy="28" r="5" fill="#ff605c"/><circle cx="44" cy="28" r="5" fill="#ffbd44"/><circle cx="60" cy="28" r="5" fill="#00ca4e"/>{text(450,34,title,18,"#bae6fd","middle")}{body}</svg>'

def render_cards(user, stars):
    repos = user["repositories"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    body = ""
    for i,(label,value) in enumerate([("PUBLIC REPOS",repos["totalCount"]),("REPO STARS",stars),("FOLLOWERS",user["followers"]["totalCount"]),("YEAR CONTRIBUTIONS",cal["totalContributions"])]):
        x=20+(i%2)*435; y=50+(i//2)*100
        body+=f'<rect x="{x}" y="{y}" width="425" height="90" rx="12" fill="#b8d8f5" fill-opacity=".08" stroke="#7dd3fc" stroke-opacity=".2"/>'
        body+=text(x+212,y+39,value,32,"#e0f2fe","middle")+text(x+212,y+68,label,16,"#a5d8ff","middle")
    stats_svg = panel("CYBERGLASS / STATISTICS",260,body)
    palette={"NONE":"#24364b","FIRST_QUARTILE":"#245779","SECOND_QUARTILE":"#287da8","THIRD_QUARTILE":"#38bdf8","FOURTH_QUARTILE":"#bae6fd"}
    body=""
    previous_month = None
    for i,week in enumerate(cal["weeks"]):
        for day in week["contributionDays"]:
            d=datetime.date.fromisoformat(day["date"])
            x=47+i*15; y=67+((d.weekday()+1)%7)*15
            body+=f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{palette.get(day["contributionLevel"], palette["NONE"])}"><title>{day["date"]}: {day["contributionCount"]} contributions</title></rect>'
        if week["contributionDays"]:
            month = datetime.date.fromisoformat(week["contributionDays"][0]["date"]).month
            if month != previous_month:
                body+=text(47+i*15,60,datetime.date.fromisoformat(week["contributionDays"][0]["date"]).strftime("%b"),12,"#a5d8ff")
            previous_month = month
    body+=text(47,200,f'{cal["totalContributions"]} contributions in the past year',16,"#bae6fd")
    for i,c in enumerate(palette.values()): body+=f'<rect x="{740+i*18}" y="185" width="14" height="14" rx="3" fill="{c}"/>'
    return stats_svg, panel("CYBERGLASS / CONTRIBUTION MATRIX",220,body)


def main():
    user, stars = fetch_stats(os.environ["GITHUB_REPOSITORY_OWNER"])
    stats, contributions = render_cards(user, stars)
    assets = pathlib.Path("assets")
    assets.mkdir(exist_ok=True)
    (assets / "stats.svg").write_text(stats, encoding="utf-8")
    (assets / "contributions.svg").write_text(contributions, encoding="utf-8")


if __name__ == "__main__":
    main()
