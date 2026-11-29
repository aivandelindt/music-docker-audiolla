const repository = "https://github.com/aivandelindt/music-docker-audiolla";
const baseUrl = "/music-docker-audiolla/";
const hasOpenAPI = true;

export default {
  title: "audiolla",
  tagline: "Audio editing, analysis and generation",
  url: "https://aivandelindt.github.io",
  baseUrl,
  trailingSlash: true,
  future: { faster: { rspackBundler: true, swcJsLoader: true } },
  organizationName: "aivandelindt",
  projectName: "music-docker-audiolla",
  onBrokenLinks: "throw",
  markdown: { format: "detect", hooks: { onBrokenMarkdownLinks: "throw" } },
  staticDirectories: [".assets"],
  presets: [
    ["classic", {
      blog: false,
      sitemap: { ignorePatterns: [baseUrl + "search", baseUrl + "search/"] },
      theme: { customCss: "./src/css/theme.css" },
      docs: {
        path: ".content",
        routeBasePath: "/",
        sidebarPath: "./sidebars.mjs",
        ...(hasOpenAPI ? { docItemComponent: "@theme/ApiItem" } : {}),
        editUrl: ({ docPath }) => docPath.startsWith("reference/")
          ? undefined
          : repository + "/edit/main/docs/" + docPath,
      },
    }],
  ],
  plugins: hasOpenAPI ? [["docusaurus-plugin-openapi-docs", {
    id: "api",
    docsPluginId: "classic",
    config: {
      reference: {
        specPath: ".assets/reference/openapi.yaml",
        outputDir: ".content/reference",
        showInfoPage: false,
        hideSendButton: true,
        sidebarOptions: { groupPathsBy: "tag" },
      },
    },
  }]] : [],
  themes: [
    ...(hasOpenAPI ? ["docusaurus-theme-openapi-docs"] : []),
    ["@easyops-cn/docusaurus-search-local", {
      docsDir: ".content",
      docsRouteBasePath: "/",
      indexBlog: false,
      hashed: true,
    }],
  ],
  themeConfig: {
    navbar: {
      title: "audiolla",
      items: [
        { href: repository, label: "GitHub", position: "right" },
        { href: repository + "/blob/main/CHANGELOG.md", label: "Changelog", position: "right" },
      ],
    },
    colorMode: { defaultMode: "dark" },
  },
};
