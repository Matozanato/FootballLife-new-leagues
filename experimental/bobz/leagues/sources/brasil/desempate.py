"""Ajusta o desempate das partidas carregadas no Sider 7."""
from pathlib import Path

FUNCAO = """-- CBF Copa Verde art. 23; FPF Copa Paulista art. 17.
function m.desempate_regional(ctx, options)
    local cup, phase, leg = ctx.tournament_id, ctx.match_info, ctx.match_leg
    if type(phase) ~= "number" then return end
    local penalties
    if cup == 1017 and phase == 51 then
        penalties = 1
    elseif (cup == 1017 and phase >= 52 and phase <= 53)
        or (cup == 73 and phase >= 50 and phase <= 53) then
        if leg ~= 1 and leg ~= 2 then return end
        penalties = leg == 2 and 1 or 0
    else
        return
    end
    if options.extra_time == 0 and options.penalties == penalties then return end
    options.extra_time, options.penalties = 0, penalties
    return options
end

"""

def loader(raw):
    s=raw.decode("utf8")
    reg='    ctx.register("set_match_settings", m.desempate_regional)'
    if s.count(reg)==1 and s.count("function m.desempate_regional(")==1:return raw
    a="function m.init(ctx)"
    b="    local config = m.parse(world:gmatch("
    if s.count(a)!=1 or s.count(b)!=1 or reg in s:raise ValueError("Leitor Sider incompatível")
    nl="\r\n" if b"\r\n" in raw else "\n"
    return s.replace(a,FUNCAO.replace("\n",nl)+a).replace(b,reg+nl+b).encode("utf8")
