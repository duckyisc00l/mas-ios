
// ---- Monika After Story: landscape lock (appended to a source file of the Ren'Py iPhone app at build time) ----
// The game is landscape only. Inside LiveContainer the host app allows upright, so iOS could turn the game
// upright (the menu drawn small in a corner). This makes every view controller, the app delegate and every
// window scene answer "landscape only", from the moment the app's code loads.
#import <UIKit/UIKit.h>
#import <objc/runtime.h>

static UIInterfaceOrientationMask MASLand_mask(id self, SEL _cmd) { return UIInterfaceOrientationMaskLandscape; }
static UIInterfaceOrientation MASLand_pref(id self, SEL _cmd) { return UIInterfaceOrientationLandscapeRight; }
static BOOL MASLand_yes(id self, SEL _cmd) { return YES; }
static UIInterfaceOrientationMask MASLand_appMask(id self, SEL _cmd, UIApplication *app, UIWindow *win) {
    return UIInterfaceOrientationMaskLandscape;
}

@interface MASLandscapeLock : NSObject
@end

@implementation MASLandscapeLock

+ (void)patchViewControllers {
    Class base = [UIViewController class];
    unsigned int n = 0;
    Class *classes = objc_copyClassList(&n);
    for (unsigned int i = 0; i < n; i++) {
        Class c = classes[i];
        BOOL isVC = NO;
        for (Class s = c; s != Nil; s = class_getSuperclass(s)) {
            if (s == base) { isVC = YES; break; }
        }
        if (!isVC) continue;
        class_replaceMethod(c, @selector(supportedInterfaceOrientations), (IMP)MASLand_mask, "Q@:");
        class_replaceMethod(c, @selector(preferredInterfaceOrientationForPresentation), (IMP)MASLand_pref, "q@:");
        class_replaceMethod(c, @selector(shouldAutorotate), (IMP)MASLand_yes, "B@:");
    }
    free(classes);
}

+ (void)patchAppDelegate {
    id d = [UIApplication sharedApplication].delegate;
    if (d) {
        class_replaceMethod([d class], @selector(application:supportedInterfaceOrientationsForWindow:),
                            (IMP)MASLand_appMask, "Q@:@@");
    }
}

+ (void)turnScenesLandscape {
    if (@available(iOS 16.0, *)) {
        for (UIScene *scene in [UIApplication sharedApplication].connectedScenes) {
            if (![scene isKindOfClass:[UIWindowScene class]]) continue;
            UIWindowScene *ws = (UIWindowScene *)scene;
            for (UIWindow *w in ws.windows) {
                [w.rootViewController setNeedsUpdateOfSupportedInterfaceOrientations];
            }
            UIWindowSceneGeometryPreferencesIOS *p =
                [[UIWindowSceneGeometryPreferencesIOS alloc] initWithInterfaceOrientations:UIInterfaceOrientationMaskLandscape];
            [ws requestGeometryUpdateWithPreferences:p errorHandler:nil];
        }
    } else {
        [UIViewController attemptRotationToDeviceOrientation];
    }
}

+ (void)load {
    [self patchViewControllers];
    [[NSNotificationCenter defaultCenter] addObserverForName:UIApplicationDidFinishLaunchingNotification
                                                      object:nil queue:[NSOperationQueue mainQueue]
                                                  usingBlock:^(NSNotification *note) {
        [MASLandscapeLock patchViewControllers];   // classes loaded since (e.g. SDL's) are covered too
        [MASLandscapeLock patchAppDelegate];
        [MASLandscapeLock turnScenesLandscape];
    }];
    // and keep the scene landscape whenever the app comes back or the phone turns
    for (NSString *name in @[UIApplicationDidBecomeActiveNotification, UIDeviceOrientationDidChangeNotification]) {
        [[NSNotificationCenter defaultCenter] addObserverForName:name object:nil queue:[NSOperationQueue mainQueue]
                                                      usingBlock:^(NSNotification *note) {
            [MASLandscapeLock patchAppDelegate];
            [MASLandscapeLock turnScenesLandscape];
        }];
    }
}

@end
