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
require('if(BoolPref(@"iconFrame",YES))', "Guest and host glass icon bases enabled by default")
require('key:@"iconFrame" defaultValue:YES', "settings switch default")
require('SetPref(@"iconFrame",@YES)', "reset restores glass icon bases")
require('CGFloat compactRowWidth=MAX(88,CGRectGetWidth(self.appsScroll.bounds));', "full-width compact hit targets")
require('CGFloat rowWidth=MAX(216,CGRectGetWidth(self.appsScroll.bounds));', "normal rows follow the wider drawer")
require('_pw=_compact?108:310;', "settings preview uses the same drawer width")
require('NSUInteger compactActionCount=3+((!FMHostUI()&&BoolPref(@"showRestart",YES))?1:0)+([LCOrbitMultitask isPiPActive]?1:0);', "preview measurement reserves compact actions plus optional Guest Restart and PiP")
require('CGFloat footerHeight=10+footerCount*63+3;', "preview footer height matches the live drawer")
require('if(_favorites.count) {', "preview omits an empty/redundant favorites strip")
require('CGFloat target=small?(compact?MIN(620,', "compact panel height fits app shelf plus footer")

footer = source.split("- (void)buildAppFooter:(UIView *)glass {", 1)[1].split("\n- (", 1)[0]
for action in ('@"返回首页"', '@"设置"', '@"收起菜单"'):
    if action not in footer:
        raise AssertionError(f"compact footer missing accessible action {action}")
if 'compact?50:36' not in footer:
    raise AssertionError("compact footer tiles must keep their 50pt icon-tile style")

preview = source.split("- (void)buildContents {", 1)[1].split("\n- (void)build {", 1)[0]
for symbol in ('@"house.fill"', '@"gearshape.fill"', '@"chevron.compact.left"', '@"arrow.clockwise"', '@"pip.exit"'):
    if symbol not in preview:
        raise AssertionError(f"preview footer missing {symbol}")

print("FloatingMenu compact/normal drawer layout regression: PASS")
