export default defineAppConfig({
  ui: {
    colors: {
      primary: 'leaf',
      secondary: 'soil',
      neutral: 'stone'
    },
    // Menus open above floating panels such as the planning grid's cell popover.
    select: {
      slots: {
        content: 'z-60'
      }
    },
    selectMenu: {
      slots: {
        content: 'z-60'
      }
    }
  }
})
