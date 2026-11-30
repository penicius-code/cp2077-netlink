// Cyberslop Kiroshi NetLink 1.7.3 (2026-11-29)
// Browser home page drawn twice (2026-11-29, bug report: in NetLink, scrolling the home page showed two sets of icons and
// labels on top of each other; after opening a site and going back it was fine).
//
// Cause (vanilla BrowserController, browserController.swift): LoadWebPage cancels a pending page spawn and calls
// UnloadCurrentWebsite, which clears the page container only when m_currentPage is set. When the page is
// requested twice before the first spawn has called back (NetLink opens the computer and zooms in within a few
// frames; SetDefaultPage on init, again on zoom-in), m_currentPage is still null, so the first page widget stays
// in the container and the second one is spawned next to it. Browser Extension's home page paging
// (FillCustomHomePage) refills only m_currentPage, the newer one, so the old one keeps showing page 1 under it.
// Opening any site goes through UnloadCurrentWebsite with m_currentPage set, which removes both.
//
// Fix: when a page has spawned, every other widget in the page container is a leftover; remove it before the
// page is set up (vanilla, Browser Extension and Virtual Atelier wraps then run as before). Applies to every
// in-game computer, not only NetLink.

@wrapMethod(BrowserController)
protected cb func OnPageSpawned(widget: ref<inkWidget>, userData: ref<IScriptable>) -> Bool {
  let root: ref<inkCompoundWidget> = inkWidgetRef.Get(this.m_pageContentRoot) as inkCompoundWidget;
  if IsDefined(root) && IsDefined(widget) {
    let i: Int32 = root.GetNumChildren() - 1;
    while i >= 0 {
      let child: wref<inkWidget> = root.GetWidgetByIndex(i);
      if IsDefined(child) && child != widget {
        root.RemoveChild(child);
      };
      i -= 1;
    };
  };
  return wrappedMethod(widget, userData);
}
