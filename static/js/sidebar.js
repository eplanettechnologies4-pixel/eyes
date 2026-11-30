(function () {
  const PIN_KEY = "vc_sidebar_pinned";
  const sidebar = document.getElementById("vcSidebar");
  const pinBtn = document.getElementById("vcSidebarPinBtn");
  const mobileDrawerEl = document.getElementById("vcMobileSidebar");
  if (!sidebar) return;

  let leaveTimer = null;
  const isPinned = () => document.documentElement.classList.contains("vc-sidebar-pinned");
  const isDesktop = () => window.innerWidth >= 992;

  function syncTooltips() {
    if (!window.bootstrap) return;
    const shouldShow = isDesktop() && !isPinned() && !sidebar.classList.contains("is-expanded");
    sidebar.querySelectorAll("[data-vc-tooltip]").forEach((el) => {
      const existing = window.bootstrap.Tooltip.getInstance(el);
      if (shouldShow) {
        if (!existing) {
          new window.bootstrap.Tooltip(el, {
            placement: "right",
            trigger: "hover",
            title: el.dataset.vcTooltip,
          });
        }
      } else if (existing) {
        existing.dispose();
      }
    });
  }

  function expandHover() {
    if (!isDesktop() || isPinned()) return;
    if (leaveTimer) {
      clearTimeout(leaveTimer);
      leaveTimer = null;
    }
    sidebar.classList.add("is-expanded", "is-hover-expanded");
    syncTooltips();
  }

  function collapseHover() {
    if (!isDesktop() || isPinned()) return;
    if (leaveTimer) clearTimeout(leaveTimer);
    leaveTimer = setTimeout(() => {
      sidebar.classList.remove("is-expanded", "is-hover-expanded");
      // Close submenus that were opened temporarily unless they contain an active item
      sidebar.querySelectorAll(".vc-submenu").forEach((sub) => {
        if (!sub.querySelector(".is-active")) {
          sub.classList.remove("is-open");
          const btn = sidebar.querySelector(`[aria-controls="${sub.id}"]`);
          if (btn) btn.setAttribute("aria-expanded", "false");
        }
      });
      syncTooltips();
    }, 150);
  }

  sidebar.addEventListener("mouseenter", expandHover);
  sidebar.addEventListener("mouseleave", collapseHover);
  sidebar.addEventListener("focusin", () => {
    if (isDesktop() && !isPinned()) expandHover();
  });
  sidebar.addEventListener("focusout", (e) => {
    if (isDesktop() && !isPinned() && !sidebar.contains(e.relatedTarget)) {
      collapseHover();
    }
  });

  if (pinBtn) {
    pinBtn.addEventListener("click", () => {
      const next = !isPinned();
      document.documentElement.classList.toggle("vc-sidebar-pinned", next);
      localStorage.setItem(PIN_KEY, next ? "1" : "0");
      pinBtn.setAttribute("aria-pressed", next ? "true" : "false");
      if (next) {
        sidebar.classList.add("is-expanded");
        sidebar.classList.remove("is-hover-expanded");
      } else {
        sidebar.classList.remove("is-expanded", "is-hover-expanded");
      }
      syncTooltips();
    });
    pinBtn.setAttribute("aria-pressed", isPinned() ? "true" : "false");
  }

  // Accordion submenus (both desktop sidebar and mobile drawer)
  document.querySelectorAll(".vc-nav-group-btn").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      if (isDesktop() && !isPinned() && !sidebar.classList.contains("is-expanded")) {
        expandHover();
      }
      const targetId = btn.getAttribute("aria-controls");
      const sub = document.getElementById(targetId);
      if (!sub) return;
      const open = sub.classList.toggle("is-open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  });

  // Keyboard navigation inside sidebar
  sidebar.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !isPinned()) {
      sidebar.classList.remove("is-expanded", "is-hover-expanded");
      document.activeElement?.blur();
      syncTooltips();
      return;
    }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      const items = Array.from(sidebar.querySelectorAll("a.vc-nav-item, button.vc-nav-group-btn, a.vc-submenu-link")).filter(
        (el) => el.offsetParent !== null
      );
      const idx = items.indexOf(document.activeElement);
      if (idx === -1) return;
      e.preventDefault();
      const nextIdx = e.key === "ArrowDown" ? (idx + 1) % items.length : (idx - 1 + items.length) % items.length;
      items[nextIdx].focus();
    }
  });

  // Mobile drawer: close on link tap
  if (mobileDrawerEl && window.bootstrap) {
    mobileDrawerEl.querySelectorAll("a[href]").forEach((link) => {
      link.addEventListener("click", () => {
        const instance = window.bootstrap.Offcanvas.getInstance(mobileDrawerEl);
        if (instance) instance.hide();
      });
    });
  }

  window.addEventListener("resize", syncTooltips);
  syncTooltips();
})();
