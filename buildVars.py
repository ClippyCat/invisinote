# -*- coding: UTF-8 -*-

# Build customizations
# Change this file instead of sconstruct or manifest files, whenever possible.


# Since some strings in `addon_info` are translatable,
# we need to include them in the .po files.
# Gettext recognizes only strings given as parameters to the `_` function.
# To avoid initializing translations in this module we simply roll our own "fake" `_` function
# which returns whatever is given to it as an argument.
def _(arg):
	return arg


# Add-on information variables
addon_info = {
	# add-on Name/identifier, internal for NVDA
	"addon_name": "invisinote",
	# Add-on summary/title, usually the user visible name of the add-on
	# Translators: Summary/title for this add-on
	# to be shown on installation and add-on information found in add-on store
	"addon_summary": _("invisinote"),
	# Add-on description
	# Translators: Long description to be shown for this add-on on add-on information from add-on store
	"addon_description": _("""Invisinote is an NVDA add-on for reading plain-text notes without leaving the application you are working in. No window opens and focus never moves: the notes are loaded into memory and you browse them entirely with keyboard gestures, while the app you are in keeps the focus.

Folders and notes:
- NVDA+ALT+P: open the current folder in File Explorer
- NVDA+ALT+F: open the current note in its default app
- NVDA+ALT+[: previous folder
- NVDA+ALT+]: next folder
- NVDA+ALT+N: load the notes in the current folder
- NVDA+ALT+U: previous note
- NVDA+ALT+O: next note

Reading:
- NVDA+ALT+SHIFT+A: read the whole note
- NVDA+ALT+I: previous line
- NVDA+ALT+K: next line
- NVDA+ALT+J: previous word
- NVDA+ALT+L: next word
- NVDA+ALT+,: previous character
- NVDA+ALT+.: next character
- NVDA+ALT+H: start of line
- NVDA+ALT+': end of line
- NVDA+ALT+Space: turn Markdown navigation on or off. While it is on, single keys jump through the note's Markdown exactly like the Markdown Navigator add-on (H, 1 to 6, I, L, T, Q, C, S, X, K, G, B, E, D, F, M, comma, Space or Enter on a link, NVDA+K, and Ctrl+Alt table keys); add Shift to go back

Copying:
- NVDA+ALT+A: copy the whole note
- NVDA+ALT+;: copy the current line
- NVDA+ALT+F9: set the selection start at the current position
- NVDA+ALT+F10: set the selection end; press twice to copy the selection
- NVDA+ALT+BACKSPACE: clear the selection markers

Encoding:
- NVDA+ALT+E: switch to the next note encoding
- NVDA+ALT+SHIFT+E: switch to the previous note encoding
- NVDA+ALT+B: switch between speech and braille output and braille-only output

Settings live in NVDA's Settings dialog under the Invisinote category. An Open Invisinote settings command that jumps straight to that category is available in NVDA's Input Gestures dialog, under the invisinote category, if you would like to assign a shortcut of your own.
"""),
	# version
	"addon_version": "1.7",
	# Author(s)
	"addon_author": "ClippyCat",
	# URL for the add-on documentation support
	"addon_url": "https://github.com/ClippyCat/invisinote",
	# URL for the add-on repository where the source code can be found
	"addon_sourceURL": "https://github.com/ClippyCat/invisinote",
	# Documentation file name
	"addon_docFileName": "readme.html",
	# Minimum NVDA version supported (e.g. "2019.3.0", minor version is optional)
	"addon_minimumNVDAVersion": "2024.1.0",
	# Last NVDA version supported/tested (e.g. "2024.4.0", ideally more recent than minimum version)
	"addon_lastTestedNVDAVersion": "2026.1",
	# Add-on update channel (default is None, denoting stable releases,
	# and for development releases, use "dev".)
	# Do not change unless you know what you are doing!
	"addon_updateChannel": None,
	# Add-on license such as GPL 2
	"addon_license": "GPL 2",
	# URL for the license document the ad-on is licensed under
	"addon_licenseURL": "https://www.gnu.org/licenses/gpl-2.0.html",
}

# Define the python files that are the sources of your add-on.
# You can either list every file (using ""/") as a path separator,
# or use glob expressions.
# For example to include all files with a ".py" extension from the "globalPlugins" dir of your add-on
# the list can be written as follows:
# pythonSources = ["addon/globalPlugins/*.py"]
# For more information on SCons Glob expressions please take a look at:
# https://scons.org/doc/production/HTML/scons-user/apd.html
pythonSources = ["addon/globalPlugins/*.py"]

# Files that contain strings for translation. Usually your python sources
i18nSources = pythonSources + ["buildVars.py"]

# Files that will be ignored when building the nvda-addon file
# Paths are relative to the addon directory, not to the root directory of your addon sources.
excludedFiles = []

# Base language for the NVDA add-on
# If your add-on is written in a language other than english, modify this variable.
# For example, set baseLanguage to "es" if your add-on is primarily written in spanish.
# You must also edit .gitignore file to specify base language files to be ignored.
baseLanguage = "en"

# Markdown extensions for add-on documentation
# Most add-ons do not require additional Markdown extensions.
# If you need to add support for markup such as tables, fill out the below list.
# Extensions string must be of the form "markdown.extensions.extensionName"
# e.g. "markdown.extensions.tables" to add tables.
markdownExtensions = []

# Custom braille translation tables
# If your add-on includes custom braille tables (most will not), fill out this dictionary.
# Each key is a dictionary named according to braille table file name,
# with keys inside recording the following attributes:
# displayName (name of the table shown to users and translatable),
# contracted (contracted (True) or uncontracted (False) braille code),
# output (shown in output table list),
# input (shown in input table list).
brailleTables = {}

# Custom speech symbol dictionaries
# Symbol dictionary files reside in the locale folder, e.g. `locale\en`, and are named `symbols-<name>.dic`.
# If your add-on includes custom speech symbol dictionaries (most will not), fill out this dictionary.
# Each key is the name of the dictionary,
# with keys inside recording the following attributes:
# displayName (name of the speech dictionary shown to users and translatable),
# mandatory (True when always enabled, False when not.
symbolDictionaries = {}
