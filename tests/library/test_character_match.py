# SPDX-License-Identifier: AGPL-3.0-only
"""角色名自动匹配测试。

对应需求原话：「你找一下现在终末地全角色名，新加的 mod 要能自动匹配角色名」。
角色表在 ``endfieldmodcontroller/characters.json``（抓自官网干员情报页，33 位干员）。
"""
from __future__ import annotations
import pytest


from endfieldmodcontroller import core


class _Env_CharacterMatchTests:
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_character_match():
    env = _Env_CharacterMatchTests()
    yield env
    env._teardown()


def test_table_loaded_from_json(env_character_match) -> None:
    """角色表应当从 characters.json 载入，而不是只有内置兜底那 17 条。"""
    entries = core.load_character_aliases()
    assert (len(entries) >= 30)
    pairs = core.character_alias_pairs()
    assert (len(pairs) >= 80)


def test_official_codenames_from_website(env_character_match) -> None:
    """官网英文代号（Mod 作者最常用的命名）必须能匹配到对应中文名。"""
    cases = {
        "estella": "埃特拉",
        "laevatain": "莱万汀",
        "perlica": "佩丽卡",
        "typhoeus": "提弗洛斯",
        "typhoea": "提弗洛斯",
        "catcher": "卡契尔",
        "wulfgard": "狼卫",
        "arclight": "弧光",
        "akekuri": "秋栗",
        "pogranichnik": "骏卫",
        "camille": "卡缪",
        "snowshine": "昼雪",
        "xaihi": "赛希",
    }
    for codename, want in cases.items():
    # 原 unittest subTest：失败粒度合并到本用例（pytest 下不再拆）
        assert (core.match_character(codename) == want)


def test_alias_variants(env_character_match) -> None:
    """常见译名变体要归到同一个角色（否则同角色互斥会失效）。"""
    cases = {
        "佩丽卡-逆兔": "佩丽卡",
        "佩利卡-逆兔": "佩丽卡",       # 乳摇表用的译名
        "塞希泳装": "赛希",            # 用户 Mod 库里的写法
        "塞西泳装": "赛希",            # 17173 编号图里的写法
        "艾维文娜泳装": "艾维文娜",
        "艾闻维娜泳装": "艾维文娜",
        "弭弗连衣裙": "弭弗",
        "弥弗连衣裙": "弭弗",
        "小羊换装": "艾尔黛拉",        # 社区简称（用户纠正：小羊是艾尔黛拉，不是昼雪）
        "18+女管理员": "女管理员",   # 2026-11-28 起管理员拆成男/女两条
    }
    for text, want in cases.items():
    # 原 unittest subTest：失败粒度合并到本用例（pytest 下不再拆）
        assert (core.match_character(text.lower()) == want)


def test_pinyin_and_separator_variants(env_character_match) -> None:
    """拼音写法（连写 / 下划线 / 连字符 / 空格）都要能识别到角色。

        用户 2026-10-01 要求：「**中文拼音也要自动识别**」——国内作者常用拼音命名目录，
        以前别名表里只有中文名 + 官网英文代号，这些写法一个都匹配不上，于是新拖进来的
        Mod 全被判成"角色不确定"。
        """
    cases = {
        "zhuangfangyi_swim": "庄方宜",
        "Zhuang_Fang-Yi v2": "庄方宜",
        "zhuang fang yi": "庄方宜",
        "chenqianyu": "陈千语",
        "Chen_Qianyu_v2": "陈千语",
        "yingshi_v2": "萤石",
        "luoxi_dress": "洛茜",
        "luoqian": "洛茜",          # 「茜」的另一种读音
        "kamiao": "卡缪",
        "kamou": "卡缪",            # pypinyin 的默认音（社区两种念法都有人用）
        "alieshi": "阿列什",         # 「什」在人名里念 shí，不是默认的 shén
        "laiwanting": "莱万汀",
        "zhou_xue": "昼雪",
        "ai-wei-wen-na": "艾维文娜",
        "antaer": "安塔尔",
    }
    for text, want in cases.items():
    # 原 unittest subTest：失败粒度合并到本用例（pytest 下不再拆）
        assert (core.match_character(text.lower()) == want)


def test_pinyin_does_not_invent_characters(env_character_match) -> None:
    """别为了拼音把无关的名字也认成角色（误报会让"同角色互斥"乱掉）。"""
    for text in ("emily_fox_unrelated", "random_pack_zzz", "sample_mod"):
    # 原 unittest subTest：失败粒度合并到本用例（pytest 下不再拆）
        assert (core.match_character(text.lower()) == "")
        assert (core.match_character_detail(text.lower())["confidence"] == "none")


def test_guess_character_by_longest_related_text(env_character_match) -> None:
    """**预识别**：说不清归属时按"和哪个角色相关字数最多"猜一个（用户 2026-10-01 要求）。

        用户原话：「还要对一些没法完全确定归属的 Mod 进行预识别，就是匹配与哪个角色相关
        字数最多，比如杰哥属于洁尔佩塔，但**预识别过的还是要显示那个黄字无法确认归属**」
        → 所以预识别只写进 `guess`，**不能**抬高 `confidence`。
        """
    detail = core.match_character_detail("庄方宜和伊冯的合集")
    assert (detail["confidence"] == "low")     # 仍要用户确认
    assert (detail["character"] == "")
    assert (detail["guess"] == "庄方宜")        # 3 字 > 2 字

    detail2 = core.match_character_detail("杰哥+庄方宜 服装包")
    assert (detail2["confidence"] == "low")
    assert (detail2["guess"] == "庄方宜")

    # 社区昵称「杰哥」是洁尔佩塔的别名（用户明确指认）
    assert (core.match_character("杰哥泳装") == "洁尔佩塔")
    assert (core.match_character("jiege_swimsuit") == "洁尔佩塔")


def test_guess_is_empty_without_clues(env_character_match) -> None:
    """一点线索都没有时不许硬猜（宁可不预选，也不能乱指一个角色）。"""
    detail = core.match_character_detail("mystery_pack_zzz")
    assert (detail["confidence"] == "none")
    assert (detail["guess"] == "")
    assert (detail["candidates"] == [])


def test_guess_matches_character_when_confident(env_character_match) -> None:
    """高置信时 guess 与判定一致（前端可以用同一套逻辑预选）。"""
    detail = core.match_character_detail("estella_fat")
    assert (detail["confidence"] == "high")
    assert (detail["character"] == "埃特拉")
    assert (detail["guess"] == "埃特拉")


def test_leading_name_wins_over_parenthetical(env_character_match) -> None:
    """名称开头的角色名优先于括号说明文字里的其它角色名。

        真实用例：`萤石去紧身衣…（会和黎风、伊冯等角色有贴图错误）` 应当判成「萤石」，
        而不是被括号里的「伊冯」抢走。
        """
    text = "萤石去紧身衣+z键尾巴萤石去除紧身衣去尾巴（会和黎风、伊冯等角色有贴图错误）"
    assert (core.match_character(text.lower()) == "萤石")


def test_no_character_returns_empty(env_character_match) -> None:
    assert (core.match_character("completely_unrelated_mod") == "")


def test_infer_kind_and_group_uses_table(env_character_match) -> None:
    """扫描时应当用这张表归类，而不是只按第一层目录名。"""
    assert (core.infer_kind_and_group(["estella_fat"], {}) == ("character", "埃特拉"))
    assert (core.infer_kind_and_group(["laevatain_bikini"], {}) == ("character", "莱万汀"))
    # 元数据显式给了 group 时优先用元数据
    assert (core.infer_kind_and_group(["whatever"], {"group": "自定义角色"}) == ("character", "自定义角色"))
    # 依赖仍然按关键词识别
    assert (core.infer_kind_and_group(["_deps", "RabbitFX"], {})[0] == "dependency")


def test_mimino_on_duty_and_site_category_path(env_character_match) -> None:
    """米米诺标题与香蕉网多级站点分类路径都必须高置信度识别为「米米诺」。"""
    detail = core.match_character_detail("米米诺 出警中 On Duty")
    assert detail["confidence"] == "high"
    assert detail["character"] == "米米诺"

    en_detail = core.match_character_detail("Mimino On Duty")
    assert en_detail["confidence"] == "high"
    assert en_detail["character"] == "米米诺"

    # 多级路径以前整串匹配会因超过 LEADING_NAME_LIMIT 而误判成 low
    from endfieldmodcontroller.adapters.library_ports import build_ports
    from endfieldmodcontroller.usecases.library import characters as uc_chars

    assert uc_chars.site_category_character(
        build_ports(), {"site_category": "Skins / Operators / Mimino"}
    ) == "米米诺"


def test_fallback_aliases_include_mimino(env_character_match) -> None:
    """内置兜底表必须包含米米诺，避免表损坏/缺失时认不出来。"""
    from endfieldmodcontroller.mods.constants import CHARACTER_ALIASES

    names = {name for name, _ in CHARACTER_ALIASES}
    assert "米米诺" in names
