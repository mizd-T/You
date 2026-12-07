from pathlib import Path

root = Path(__file__).resolve().parents[2]
source = (root / "LCFloatingMenu" / "LCFloatingMenu.m").read_text()

def require(fragment, label):
    if fragment not in source:
        raise AssertionError(f"missing {label}: {fragment}")

require("compact?108:310", "108pt compact / 310pt normal drawer widths")
require("pinnedForHeader.count>0 && pinnedForHeader.count<appCount", "favorites shortcut only when it avoids duplicating the full app list")
require("NSUInteger compactActions=3+((!FMHostUI()&&BoolPref(@\"showRestart\",YES))?1:0)+([LCOrbitMultitask isPiPActive]?1:0);", "three fixed compact footer controls plus optional Guest Restart and PiP")
require('NSStringFromSelector(@selector(compactReturnHome))', "compact Home action")
require('NSStringFromSelector(@selector(openSettings))', "compact Settings action")
require('NSStringFromSelector(@selector(toggle))', "compact Collapse action")
require('@"key":@"menuCompactIconSize",@"title":@"图标模式图标大小",@"min":@28,@"max":@50,@"default":@50', "50pt compact icon default")
require('if(BoolPref(@"iconFrame",NO))', "extra icon plates are opt-in, not the default")
require('key:@"iconFrame" defaultValue:NO', "icon plate setting defaults off")
require('SetPref(@"iconFrame",@NO)', "reset restores the cleaner icon treatment")
require('CGFloat compactRowWidth=MAX(88,CGRectGetWidth(self.appsScroll.bounds));', "full-width compact hit targets")
require('CGFloat rowWidth=MAX(216,CGRectGetWidth(self.appsScroll.bounds));', "normal rows follow the wider drawer")
require('_pw=_compact?108:310;', "settings preview uses the same drawer width")
require('NSUInteger compactActionCount=3+((!FMHostUI()&&BoolPref(@"showRestart",YES))?1:0)+([LCOrbitMultitask isPiPActive]?1:0);', "preview measurement reserves compact actions plus optional Guest Restart and PiP")
require('CGFloat footerHeight=10+footerCount*63+3;', "preview footer height matches the live drawer")
require('if(_favorites.count) {', "preview omits an empty/redundant favorites strip")
require('CGFloat target=small?(compact?MIN(620,', "compact panel height fits app shelf plus footer")

require('return BoolPref(@"clearGlass",YES);', "native clear glass is the iOS 26+ default")
require('BOOL wantsBacking=strong && !compactDrawer && (FMHostUI() || (nativeGlass && FMMenuDark()));',
        "compact drawer avoids the extra opaque material backing")
require('FMHostUI()?(FMClearGlassEnabled()?.66:.78):FMReadableRowAlpha()',
        "list rows use restrained translucent fills")
require('tileSize=compact?44:36', "compact action tiles use the smaller 44pt optical size")
require('configurationWithPointSize:compact?20:22', "compact action glyphs are proportionate")
require('controlPressed:', "native press feedback is installed")
require('controlReleased:', "native spring release feedback is installed")

footer = source.split("- (void)buildAppFooter:(UIView *)glass {", 1)[1].split("\n- (", 1)[0]
for action in ('@"返回首页"', '@"设置"', '@"收起菜单"'):
    if action not in footer:
        raise AssertionError(f"compact footer missing accessible action {action}")
if 'compact?44:36' not in footer:
    raise AssertionError("compact footer actions must use the refined 44pt tile")

preview = source.split("- (void)buildContents {", 1)[1].split("\n- (void)build {", 1)[0]
for symbol in ('@"house.fill"', '@"gearshape.fill"', '@"chevron.compact.left"', '@"arrow.clockwise"', '@"pip.exit"'):
    if symbol not in preview:
        raise AssertionError(f"preview footer missing {symbol}")

print("FloatingMenu compact/normal drawer layout regression: PASS")
