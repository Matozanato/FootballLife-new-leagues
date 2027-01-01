-- Os cortes são declarados por edição. Os participantes vêm da tabela de inscrições da LiveCPK.
function m.campos_seriados(config, entries, regs)
    local function unpack_table(raw, stride)
        assert(raw, "tabela PESDB ausente para a inscrição em blocos")
        if raw:sub(4, 8) == "WESYS" then raw = assert(zlib.unpack(raw)) end
        assert(#raw > 0 and #raw % stride == 0, "tabela PESDB de inscrição incompatível")
        return raw
    end
    entries, regs = unpack_table(entries, 12), unpack_table(regs, 2352)
    local by_cid, by_rid, seasons = {}, {}, {}
    for _, block in ipairs(config.fieldblocks) do
        local cid, year, rid, start, n, total = unpack(block)
        assert(cid > 0 and cid < 1024 and year >= 2026 and year < 3000 and rid > 0 and rid < 65535
            and n >= 2 and n <= 32 and start >= 1 and total <= 255 and start + n - 1 <= total,
            "corte de inscrição fora da tabela")
        by_cid[cid] = by_cid[cid] or {}
        local key = cid .. ":" .. year
        local season = seasons[key] or {total = total, slots = {}}
        assert(season.total == total and not by_rid[year .. ":" .. rid], "regulamento repetido no corte")
        by_rid[year .. ":" .. rid], seasons[key] = true, season
        for k = start, start+n-1 do
            assert(not season.slots[k], "faixas de inscrição sobrepostas")
            season.slots[k] = true
        end
    end
    for _, season in pairs(seasons) do
        for k = 1, season.total do assert(season.slots[k], "campo com faixa descoberta") end
    end
    for i=1,#entries,12 do
        local cid = entries:byte(i+8) + 256 * entries:byte(i+11)
        local groups = by_cid[cid]
        if groups then
            local a,b,c,d = entries:byte(i,i+3)
            local id,slot = a+b*256+c*65536+d*16777216,entries:byte(i+9)
            assert(id>0 and id<=262143 and slot>0 and not groups[slot], "inscrição física repetida ou inválida")
            groups[slot] = id
        end
    end
    local owners = {}
    for i=1,#regs,2352 do
        local rid=regs:byte(i+2)+256*regs:byte(i+3)
        owners[rid]={regs:byte(i+8)+256*regs:byte(i+2320),regs:byte(i+11)%64}
    end
    for _, block in ipairs(config.fieldblocks) do
        local cid,year,rid,start,n,total = unpack(block)
        local ids=by_cid[cid]
        local seen,count={},0
        for pos,id in pairs(ids) do
            assert(pos<=total and not seen[id], "campo físico contém posição extra ou clube duplicado")
            seen[id],count=true,count+1
        end
        assert(count==total and owners[rid] and owners[rid][1]==cid and owners[rid][2]==n,
            "inscrições, proprietário ou capacidade do regulamento divergentes")
        local values={cid,year,rid,start,n,total}
        for k=start,start+n-1 do values[#values+1]=assert(ids[k]) end
        config.join[#config.join+1]={"fl26_join_field_block",values}
    end
end
