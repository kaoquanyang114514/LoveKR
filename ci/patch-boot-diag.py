#!/usr/bin/env python3
"""Inject a diagnostic prelude into LÖVE's embedded boot.lua for KRFL.

The prelude:
  * logs to <sandbox>/Documents/krfl_diag.log (visible in Files app)
  * draws a live overlay on screen (love.graphics.print + present)
  * hooks startup-relevant love.* calls so the last logged line pinpoints a hang
  * wraps love.load / love.update / love.draw / love.errorhandler

Usage: patch-boot-diag.py <love-src-dir>
"""
import pathlib
import sys

src = pathlib.Path(sys.argv[1])
boot = src / "src" / "modules" / "love" / "boot.lua"
text = boot.read_text()

PART1 = r'''
	-- >>> KRFL_DIAG part 1 (hooks) <<<
	do
		local _g = love.graphics
		local _fs = love.filesystem

		local _lines = {}
		local _logf = nil
		local _docpath = nil
		local _font = nil
		local _lua = _G

		do
			local ok, sd = pcall(function() return _fs.getSaveDirectory() end)
			if ok and type(sd) == "string" then
				local base = sd:match("^(.-)/Library/")
				if base then _docpath = base .. "/Documents/krfl_diag.log" end
				if not _docpath then _docpath = sd .. "/krfl_diag.log" end
			end
			if _docpath then
				local okf, f = pcall(io.open, _docpath, "w")
				if okf and f then _logf = f end
			end
		end

		local function _now()
			local t = 0
			if love.timer and love.timer.getTime then
				local ok, v = pcall(love.timer.getTime)
				if ok and v then t = v end
			end
			return string.format("%8.3f", t)
		end

		local _busy = false
		local function _draw_overlay()
			if _busy then return end
			if not (_g and _g.isCreated and _g.isCreated()) then return end
			_busy = true
			local ok = pcall(function()
				if not _font then
					local okf, f = pcall(_g.newFont, 12)
					_font = okf and f or nil
				end
				_g.push("all")
				_g.origin()
				_g.setScissor()
				local w, h = _g.getDimensions()
				local lh = 15
				local n = #_lines
				_g.setColor(0, 0, 0, 0.86)
				_g.rectangle("fill", 0, 0, w, math.min(h, lh * n + 8))
				_g.setColor(1, 1, 0.35, 1)
				if _font then _g.setFont(_font) end
				for i = 1, n do
					_g.print(_lines[i], 6, 4 + (i - 1) * lh)
				end
				_g.pop()
			end)
			_busy = false
			if ok then pcall(_g.present) end
		end

		local function _diag(msg)
			local line = _now() .. " " .. tostring(msg)
			if _logf then
				pcall(function() _logf:write(line .. "\n"); _logf:flush() end)
			end
			table.insert(_lines, line)
			while #_lines > 45 do table.remove(_lines, 1) end
			_draw_overlay()
		end

		_lua.krfl_diag = _diag
		_lua.krfl_diag_path = _docpath

		_diag("DIAG ready. log=" .. tostring(_docpath))

		local trace_on = true
		local function hook(tbl, key, label)
			if type(tbl) ~= "table" then return end
			local orig = tbl[key]
			if type(orig) ~= "function" then return end
			tbl[key] = function(...)
				if trace_on then
					local args = ""
					local n = select("#", ...)
					if n > 0 then
						local a = { ... }
						local out = {}
						for i = 1, math.min(#a, 2) do out[#out + 1] = tostring(a[i]) end
						args = "(" .. table.concat(out, ", "):sub(1, 70) .. ")"
					end
					_diag("> " .. label .. args)
				end
				local res = { orig(...) }
				if trace_on then _diag("< " .. label) end
				return unpack(res)
			end
		end

		hook(love.filesystem, "setIdentity", "fs.setIdentity")
		hook(love.filesystem, "mount", "fs.mount")
		hook(love.filesystem, "createDirectory", "fs.createDirectory")
		hook(love.filesystem, "getDirectoryItems", "fs.getDirectoryItems")
		hook(love.filesystem, "load", "fs.load")
		hook(love.window, "setMode", "window.setMode")
		hook(love.window, "setTitle", "window.setTitle")
		hook(love.window, "setIcon", "window.setIcon")
		hook(love.window, "setPosition", "window.setPosition")
		hook(love.image, "newImageData", "image.newImageData")
		hook(love.image, "newCompressedData", "image.newCompressedData")
		hook(love.graphics, "newImage", "gfx.newImage")
		hook(love.graphics, "newCanvas", "gfx.newCanvas")
		hook(love.graphics, "newSpriteBatch", "gfx.newSpriteBatch")
		hook(love.graphics, "newShader", "gfx.newShader")
		hook(love.graphics, "newQuad", "gfx.newQuad")
		hook(love.thread, "newThread", "thread.newThread")
		hook(love.thread, "newChannel", "thread.newChannel")
		hook(love.mouse, "newCursor", "mouse.newCursor")
		hook(love.mouse, "setCursor", "mouse.setCursor")
		hook(love.audio, "newSource", "audio.newSource")
		hook(love.system, "getProcessorCount", "sys.getProcessorCount")

		_lua.krfl_diag_trace_off = function() trace_on = false end
	end
'''

PART2 = r'''
	-- >>> KRFL_DIAG part 2 (wrap callbacks) <<<
	do
		if _G.krfl_diag then
			local _diag = _G.krfl_diag
			local _orig_load = love.load
			love.load = function(...)
				_diag("=== love.load ENTER ===")
				local args = { ... }
				local ok, err = xpcall(function() return _orig_load and _orig_load(unpack(args)) end,
					function(e) return tostring(e) .. "\n" .. debug.traceback() end)
				if not ok then
					_diag("!!! love.load ERROR: " .. tostring(err))
					error(err)
				end
				_diag("=== love.load EXIT ===")
			end

			local _orig_update = love.update
			local _uframes = 0
			love.update = function(dt)
				_uframes = _uframes + 1
				if _uframes <= 3 then _diag("=== love.update #" .. _uframes .. " ===") end
				if _orig_update then return _orig_update(dt) end
			end

			local _orig_draw = love.draw
			local _dframes = 0
			love.draw = function()
				_dframes = _dframes + 1
				if _dframes <= 3 then _diag("=== love.draw #" .. _dframes .. " ===") end
				if _orig_draw then _orig_draw() end
				if _dframes == 6 and _G.krfl_diag_trace_off then _G.krfl_diag_trace_off() end
			end

			local _orig_errh = love.errorhandler
			if type(_orig_errh) == "function" then
				love.errorhandler = function(msg)
					_diag("!!! ERRORHANDLER: " .. tostring(msg) .. "\n" .. debug.traceback())
					return _orig_errh(msg)
				end
			end

			_diag("callbacks wrapped. love.load=" .. type(love.load))
		end
	end
'''

if "KRFL_DIAG part 1" in text:
    print("boot.lua already patched, skipping")
else:
    anchor1 = '\tif love.filesystem then\n\t\tlove.filesystem._setAndroidSaveExternal(c.externalstorage)'
    assert anchor1 in text, "anchor1 not found in boot.lua"
    text = text.replace(anchor1, PART1 + "\n" + anchor1, 1)

    anchor2 = '\t\t\trequire("main")\n\t\tend\n\tend\n'
    assert anchor2 in text, "anchor2 not found in boot.lua"
    text = text.replace(anchor2, anchor2 + PART2, 1)
    boot.write_text(text)
    print("patched", boot)
