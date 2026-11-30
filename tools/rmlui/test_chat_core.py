#!/usr/bin/env python3
"""Standalone tests for api_rmlui_chat_core.lua (message classification + formatting).

Run from the repository root: python3 tools/rmlui/test_chat_core.py
"""
import sys

from lupa import LuaRuntime

CORE_PATH = "LuaUI/Widgets/api_rmlui_chat_core.lua"

failures = []


def check(name, cond, detail=""):
    if cond:
        print(f"  PASS {name}")
    else:
        print(f"  FAIL {name} {detail}")
        failures.append(name)


def run_tests():
    lua = LuaRuntime(unpack_returned_tuples=True)
    factory = lua.execute(f"return dofile('{CORE_PATH}')")
    assert factory is not None, "core did not return a factory"

    # ------------------------------------------------------------------
    # default rule set: every message type resolves to its format string
    # ------------------------------------------------------------------
    core = factory(lua.eval("{}"))
    check("factory exposes rules", core.rules is not None)

    expected_formats = {
        'player_to_allies': '#p<$playername> #a$argument',
        'player_to_player_received': '#p*$playername* $argument',
        'player_to_player_sent': '#p -> *$playername* $argument',
        'player_to_specs': '#p<$playername> #s$argument',
        'player_to_everyone': '#p<$playername> #e$argument',
        'spec_to_specs': '#s[$playername] $argument',
        'spec_to_allies': '#s[$playername] $argument',
        'spec_to_everyone': '#s[$playername] #e$argument',
        'replay_spec_to_specs': '#s[$playername (replay)] $argument',
        'replay_spec_to_allies': '#s[$playername (replay)] $argument',
        'replay_spec_to_everyone': '#s[$playername (replay)] #e$argument',
        'label': "#p *** $playername added label '$argument'",
        'point': '#p *** $playername added point',
        'autohost': '#o> $argument',
        'other': '#o$text',
        'game_message': '#o$text',
        'game_priority_message': '#o$text',
        'userinfo': '#o$text',
    }
    for msgtype, expected in expected_formats.items():
        got = core.getOutputFormat(msgtype)
        check(f"format {msgtype}", got == expected, f"got {got!r}")

    check("unknown type returns nil", core.getOutputFormat('made_up_type') is None)
    check("allies output 1 selectable",
          factory(lua.eval("{outputFormats = {player_to_allies = 1}}")).getOutputFormat('player_to_allies')
          == '#p<#e$playername#p> #a$argument')
    check("allies output 3 selectable",
          factory(lua.eval("{outputFormats = {player_to_allies = 3}}")).getOutputFormat('player_to_allies')
          == '#p<$playername> $argument')

    # ------------------------------------------------------------------
    # custom rules + output format selection
    # ------------------------------------------------------------------
    custom = lua.execute("""
        return {
            rules = {
                allies = {
                    output = {
                        { format = 'ONE $x' },
                        { format = 'TWO $x' },
                        { format = 'THREE $x' },
                    },
                },
                plain = { format = 'P $x' },
            },
            outputFormats = { allies = 2 },
        }
    """)
    core2 = factory(custom)
    check("multi-output honors selection index", core2.getOutputFormat('allies') == 'TWO $x',
          repr(core2.getOutputFormat('allies')))
    check("multi-output defaults to index 1", core2.getOutputFormat('plain') == 'P $x')
    check("getMessageRuleOptionName",
          core.getMessageRuleOptionName('player_to_allies', 'output_format')
          == 'player_to_allies_output_format')

    # ------------------------------------------------------------------
    # MessageIsChatInfo
    # ------------------------------------------------------------------
    check("chat info 'Speed set to'",
          core.MessageIsChatInfo(lua.eval("{argument = 'Speed set to 10'}")) == True)
    check("chat info 'Connection attempted'",
          core.MessageIsChatInfo(lua.eval("{argument = 'Connection attempted from x'}")) == True)
    check("chat info 'paused the game'",
          core.MessageIsChatInfo(lua.eval("{argument = 'Bob paused the game'}")) == True)
    check("chat info negative", core.MessageIsChatInfo(lua.eval("{argument = 'hello'}")) == False)
    check("chat info nil argument", core.MessageIsChatInfo(lua.eval("{}")) == False)
    check("chat info nil msg", core.MessageIsChatInfo(None) == False)

    # ------------------------------------------------------------------
    # detectHighlight
    # ------------------------------------------------------------------
    msg = lua.eval("{msgtype = 'player_to_player_received'}")
    check("private highlight default off", core.detectHighlight(msg) == False)
    check("no highlight flag set without option", msg.highlight is None)

    core_hl = factory(lua.eval(
        "{ highlight_all_private = true, highlight_filter_allies = true,"
        " highlight_filter_enemies = true, highlight_filter_specs = true }"))
    m = lua.eval("{msgtype = 'player_to_player_received'}")
    check("private highlight when enabled",
          core_hl.detectHighlight(m) == True and m.highlight == True)
    m = lua.eval("{msgtype = 'player_to_allies'}")
    check("allies highlight filter", core_hl.detectHighlight(m) == True)
    m = lua.eval("{msgtype = 'player_to_specs'}", )
    check("spec filter highlight", core_hl.detectHighlight(m) == True)
    m = lua.eval("{msgtype = 'player_to_everyone'}")
    check("everyone highlight filter", core_hl.detectHighlight(m) == True)
    m = lua.eval("{msgtype = 'autohost'}")
    check("autohost never highlighted", core_hl.detectHighlight(m) == False)
    m = lua.eval("{msgtype = 'spec_to_everyone'}")
    check("spec chat not highlighted", core_hl.detectHighlight(m) == False)
    check("detect nil msg safe", core_hl.detectHighlight(None) == False)

    # ------------------------------------------------------------------
    # hideMessage
    # ------------------------------------------------------------------
    core_hide = factory(lua.eval(
        "{ options = {"
        " hideSpec = {value = true}, hideAlly = {value = false},"
        " hidePoint = {value = true}, hideLabel = {value = false},"
        " hideLog = {value = true} } }"))
    check("hide spec msg", core_hide.hideMessage(lua.eval("{msgtype = 'spec_to_everyone'}")) == True)
    check("keep ally msg", core_hide.hideMessage(lua.eval("{msgtype = 'player_to_allies'}")) == False)
    check("hide point", core_hide.hideMessage(lua.eval("{msgtype = 'point'}")) == True)
    check("keep label", core_hide.hideMessage(lua.eval("{msgtype = 'label'}")) == False)
    check("hide log 'other'", core_hide.hideMessage(lua.eval("{msgtype = 'other'}")) == True)
    check("keep game_message", core_hide.hideMessage(lua.eval("{msgtype = 'game_message'}")) == False)
    check("hide nil msg safe", core_hide.hideMessage(None) == False)

    # ------------------------------------------------------------------
    # formatMessage: $var and #token substitution
    # ------------------------------------------------------------------
    incolors = lua.eval(
        "{['#p'] = 'P1', ['#e'] = 'E1', ['#a'] = 'A1', ['#s'] = 'S1', ['#o'] = 'O1'}")

    msg = lua.eval("{msgtype = 'player_to_allies', playername = 'Bob', argument = 'hi there'}")
    out = core.formatMessage(msg, incolors)
    check("format player_to_allies", out == "P1<Bob> A1hi there", repr(out))

    msg = lua.eval("{msgtype = 'spec_to_everyone', playername = 'Spec1', argument = 'lol'}")
    out = core.formatMessage(msg, incolors)
    check("format spec_to_everyone", out == "S1[Spec1] E1lol", repr(out))

    msg = lua.eval("{msgtype = 'other', text = 'engine says hi'}")
    out = core.formatMessage(msg, incolors)
    check("format other uses $text", out == "O1engine says hi", repr(out))

    msg = lua.eval("{msgtype = 'label', playername = 'Bob', argument = 'mex here'}")
    out = core.formatMessage(msg, incolors)
    check("format label", out == "P1 *** Bob added label 'mex here'", repr(out))

    msg = lua.eval("{msgtype = 'point', playername = 'Bob'}")
    out = core.formatMessage(msg, incolors)
    check("format point", out == "P1 *** Bob added point", repr(out))

    # missing incolor entries keep the raw token
    msg = lua.eval("{msgtype = 'autohost', argument = 'join us'}")
    out = core.formatMessage(msg, lua.eval("{}"))
    check("missing incolor keeps token", out == "#o> join us", repr(out))

    # unknown msgtype formats to empty string
    out = core.formatMessage(lua.eval("{msgtype = 'made_up_type'}"), incolors)
    check("unknown type formats empty", out == "", repr(out))

    check("format nil msg safe", core.formatMessage(None, incolors) == "")

    print()
    if failures:
        print(f"FAILED: {len(failures)} checks")
        return 1
    print("ALL PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
