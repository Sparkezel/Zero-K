--------------------------------------------------------------------------------
-- RmlUi chat console - logic core
--
-- Pure logic extracted from gui_chili_chat2_1.lua: message classification,
-- highlight detection and hide-message filtering. No engine calls: every
-- setting is read from the config table passed to CreateChatCore(), so this
-- file tests standalone.
--
-- config:
--   rules         = message rule table (defaults to MESSAGE_RULES below)
--   outputFormats = { [msgtype] = <selected output index> } for rules that
--                   define multiple output formats (defaults to 1)
--   options       = { hideSpec, hideAlly, hidePoint, hideLabel, hideLog,
--                     error_opengl_source, highlight_all_private, ... }
--                   each entry is expected to carry a `.value` boolean,
--                   matching the shared widget options table shape
--------------------------------------------------------------------------------

local MESSAGE_RULES = {
	player_to_allies = {
		name = "Player to allies message",
		output = {
			{
				name = "Only bracket in player's color, message in 'ally' color",
				format = '#p<#e$playername#p> #a$argument',
			},
			{
				name = "Playername in his color, message in 'ally' color",
				format = '#p<$playername> #a$argument',
				default = true,
			},
			{
				name = "Playername and message in player's color",
				format = '#p<$playername> $argument',
			},
		},
	},
	player_to_player_received = { format = '#p*$playername* $argument' },
	player_to_player_sent = { format = '#p -> *$playername* $argument' },
	player_to_specs = { format = '#p<$playername> #s$argument' },
	player_to_everyone = { format = '#p<$playername> #e$argument' },

	spec_to_specs = { format = '#s[$playername] $argument' },
	spec_to_allies = { format = '#s[$playername] $argument' },
	spec_to_everyone = { format = '#s[$playername] #e$argument' },

	replay_spec_to_specs = { format = '#s[$playername (replay)] $argument' },
	replay_spec_to_allies = { format = '#s[$playername (replay)] $argument' },
	replay_spec_to_everyone = { format = '#s[$playername (replay)] #e$argument' },

	label = { format = '#p *** $playername added label \'$argument\'' },
	point = { format = '#p *** $playername added point' },
	autohost = { format = '#o> $argument', noplayername = true },
	other = { format = '#o$text' },
	game_message = { format = '#o$text' },
	game_priority_message = { format = '#o$text' },
	userinfo = { format = '#o$text' },
}

-- engine console noise that should never reach the chat display
local CHAT_INFO_PATTERNS = {
	'Speed set to',
	'following',
	'Connection attempted',
	'exited',
	'is no more',
	'paused the game',
	'Sync error for',
	'Cheating is',
	'resigned',
}

local function CreateChatCore(config)
	config = config or {}
	local rules = config.rules or MESSAGE_RULES
	local outputFormats = config.outputFormats or {}

	-- Reads a boolean setting: accepts shared-widget option entries ({value = ...})
	-- as well as plain booleans, either under config.options or at config top level.
	local function getOption(name)
		local option = config.options and config.options[name]
		if type(option) == 'table' then
			return option.value
		end
		return option or config[name]
	end

	--------------------------------------------------------------------------------
	-- Case-insensitive pattern helpers
	--------------------------------------------------------------------------------

	local function nocase(s)
		return string.gsub(s, "%a", function(c)
			return string.format("[%s%s]", string.lower(c), string.upper(c))
		end)
	end

	local function escapePatternMatchChars(s)
		return string.gsub(s, "(%W)", "%%%1")
	end

	local function caseInsensitivePattern(s)
		return nocase(escapePatternMatchChars(s))
	end

	--------------------------------------------------------------------------------
	-- Output format selection
	--------------------------------------------------------------------------------

	local function getMessageRuleOptionName(msgtype, suboption)
		return msgtype .. "_" .. suboption
	end

	local function getOutputFormat(msgtype)
		local rule = rules[msgtype]
		if not rule then
			return nil
		end
		if not rule.output then
			return rule.format
		end
		local selected = outputFormats[msgtype]
		if not selected then
			-- fall back to the entry flagged default in the rule definition
			for i, output in ipairs(rule.output) do
				if output.default then
					selected = i
					break
				end
			end
		end
		local choice = rule.output[selected or 1]
		return choice and choice.format or rule.format
	end

	--------------------------------------------------------------------------------
	-- Message classification
	--------------------------------------------------------------------------------

	local function MessageIsChatInfo(msg)
		if not msg or not msg.argument then
			return false
		end
		local argument = msg.argument
		for _, pattern in ipairs(CHAT_INFO_PATTERNS) do
			if string.find(argument, pattern, 1, true) then
				return true
			end
		end
		return false
	end

	local function detectHighlight(msg)
		if not msg then
			return false
		end
		if msg.msgtype == 'player_to_player_received' and getOption('highlight_all_private') then
			msg.highlight = true
			return true
		end
		if msg.msgtype == 'player_to_allies' and getOption('highlight_filter_allies') then
			msg.highlight = true
			return true
		end
		if msg.msgtype == 'player_to_everyone' and getOption('highlight_filter_enemies') then
			msg.highlight = true
			return true
		end
		if msg.msgtype == 'player_to_specs' and getOption('highlight_filter_specs') then
			msg.highlight = true
			return true
		end
		return false
	end

	local function hideMessage(msg)
		if not msg then
			return false
		end
		if msg.msgtype == 'spec_to_everyone' and getOption('hideSpec') then return true end
		if msg.msgtype == 'player_to_allies' and getOption('hideAlly') then return true end
		if msg.msgtype == 'point' and getOption('hidePoint') then return true end
		if msg.msgtype == 'label' and getOption('hideLabel') then return true end
		if msg.msgtype == 'other' and getOption('hideLog') then return true end
		return false
	end

	--------------------------------------------------------------------------------
	-- Message formatting (colour-token substitution)
	--------------------------------------------------------------------------------

	-- Substitutes #colour tokens from `incolors` (e.g. incolors['#a']) and
	-- $var fields from the message table. Returns a plain display string.
	local function formatMessage(msg, incolors)
		if not msg then
			return ''
		end
		local format = getOutputFormat(msg.msgtype)
		if not format then
			return ''
		end
		incolors = incolors or {}
		local result = format:gsub('([%$#]%w+)', function(parameter)
			if parameter:sub(1, 1) == '$' then
				local value = msg[parameter:sub(2)]
				return value ~= nil and tostring(value) or parameter
			end
			local color = incolors[parameter]
			return color or parameter
		end)
		return result
	end

	-- Substitutes $vars in a format string using message fields only.
	local function FormatMessage(msg)
		local format = getOutputFormat(msg.msgtype)
		if not format then
			return ''
		end
		return (format:gsub('%$(%w+)', function(name)
			local value = msg[name]
			return value ~= nil and tostring(value) or name
		end))
	end

	return {
		rules = rules,
		getOutputFormat = getOutputFormat,
		getMessageRuleOptionName = getMessageRuleOptionName,
		formatMessage = formatMessage,
		MessageIsChatInfo = MessageIsChatInfo,
		detectHighlight = detectHighlight,
		hideMessage = hideMessage,
	}
end

return CreateChatCore
