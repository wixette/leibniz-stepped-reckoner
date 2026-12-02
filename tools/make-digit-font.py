"""Make the model's digit font (blender/fonts/): EB Garamond, upright, weight 500, with
its old-style figures as the digits' default forms (Blender's text tool cannot switch on the
OpenType feature 'onum'), cut down to the ten digits. Run with fontTools installed:

    python tools/make-digit-font.py path/to/EBGaramond[wght].ttf blender/fonts/LeibnizDigits-OldStyle.ttf

The source is Google Fonts' ofl/ebgaramond (SIL Open Font License 1.1, Octavio Pardo, Georg Duffner);
the output keeps the licence (blender/fonts/OFL.txt) and is renamed as a modified version.
"""
import sys

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

src, dst = sys.argv[1], sys.argv[2]
font = TTFont(src)
if "fvar" in font:
    font = instantiateVariableFont(font, {"wght": 500})
# the old-style forms the font's 'onum' feature substitutes for each digit
gsub = font["GSUB"].table
onum = {}
for fr in gsub.FeatureList.FeatureRecord:
    if fr.FeatureTag != "onum":
        continue
    for li in fr.Feature.LookupListIndex:
        for st in gsub.LookupList.Lookup[li].SubTable:
            st = getattr(st, "ExtSubTable", st)
            onum.update(getattr(st, "mapping", {}) or {})
cmap = font.getBestCmap()
new = {}
for d in "0123456789":
    g = cmap[ord(d)]
    new[ord(d)] = onum.get(g, g)
for t in font["cmap"].tables:
    if t.isUnicode():
        t.cmap.update(new)
opts = Options()
opts.layout_features = []
opts.name_IDs = ["*"]
opts.notdef_outline = True
sub = Subsetter(options=opts)
sub.populate(unicodes=[ord(d) for d in "0123456789"])
sub.subset(font)
# a modified version: renamed (OFL, Reserved Font Name rules)
for rec in font["name"].names:
    if rec.nameID in (1, 4, 16):
        rec.string = "Leibniz Digits OldStyle"
    elif rec.nameID == 6:
        rec.string = "LeibnizDigits-OldStyle"
font.save(dst)
print("digits mapped:", {chr(k): v for k, v in new.items()})
