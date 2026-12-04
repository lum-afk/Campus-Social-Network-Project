import { EditorContent, useEditor, useEditorState } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import "./posts.css";

export default function RichTextEditor({ initialContent = "", onChange }) {
  const editor = useEditor({
    extensions: [
      StarterKit.configure({
        heading: {
          levels: [1, 2, 3],
        },
        code: false,
        codeBlock: false,
        blockquote: false,
        horizontalRule: false,
        strike: false,
        link: {
          openOnClick: false,
          autolink: false,
          linkOnPaste: false,
          isAllowedUri: (url, ctx) =>
            ctx.defaultValidate(url) && /^(https?:\/\/|mailto:)/i.test(url),
        },
      }),
    ],

    content: initialContent,

    editorProps: {
      attributes: {
        class: "post-editor-content",
        "aria-label": "Write your post",
      },
    },

    onUpdate: ({ editor }) => {
      onChange(editor.getHTML(), Array.from(editor.state.doc.textContent.trim()).length);
    },
  });

  const state = useEditorState({
    editor,
    selector: ({ editor }) => ({
      bold: editor?.isActive("bold"),
      italic: editor?.isActive("italic"),
      underline: editor?.isActive("underline"),
      heading1: editor?.isActive("heading", { level: 1 }),
      heading2: editor?.isActive("heading", { level: 2 }),
      bulletList: editor?.isActive("bulletList"),
      orderedList: editor?.isActive("orderedList"),
      link: editor?.isActive("link"),
      count: Array.from(editor?.state.doc.textContent.trim() ?? "").length,
    }),
  });

  if (!editor) return null;

  function addLink() {
    const previous = editor.getAttributes("link").href ?? "";
    const url = window.prompt("Enter a link:", previous);

    if (url === null) return;

    if (url.trim() === "") {
      editor.chain().focus().extendMarkRange("link").unsetLink().run();
      return;
    }

    const cleaned = url.trim();

    if (!/^(https?:\/\/|mailto:)/i.test(cleaned)) {
      window.alert("Only HTTP, HTTPS and mailto links are allowed.");
      return;
    }

    const success = editor.chain().focus().extendMarkRange("link").setLink({ href: cleaned }).run();

    if (!success) {
      window.alert("The link could not be added.");
    }
  }

  const tools = [
    {
      label: "B",
      title: "Bold",
      active: state?.bold,
      action: () => editor.chain().focus().toggleBold().run(),
    },
    {
      label: "I",
      title: "Italic",
      active: state?.italic,
      action: () => editor.chain().focus().toggleItalic().run(),
    },
    {
      label: "U",
      title: "Underline",
      active: state?.underline,
      action: () => editor.chain().focus().toggleUnderline().run(),
    },
    {
      label: "H1",
      title: "Heading 1",
      active: state?.heading1,
      action: () => editor.chain().focus().toggleHeading({ level: 1 }).run(),
    },
    {
      label: "H2",
      title: "Heading 2",
      active: state?.heading2,
      action: () => editor.chain().focus().toggleHeading({ level: 2 }).run(),
    },
    {
      label: "• List",
      title: "Bullet list",
      active: state?.bulletList,
      action: () => editor.chain().focus().toggleBulletList().run(),
    },
    {
      label: "1. List",
      title: "Numbered list",
      active: state?.orderedList,
      action: () => editor.chain().focus().toggleOrderedList().run(),
    },
    {
      label: "Link",
      title: "Add or remove link",
      active: state?.link,
      action: addLink,
    },
  ];

  const count = state?.count ?? 0;

  return (
    <div className="post-editor">
      <div className="post-editor-toolbar">
        {tools.map((tool) => (
          <button
            key={tool.title}
            type="button"
            title={tool.title}
            aria-label={tool.title}
            aria-pressed={Boolean(tool.active)}
            className={tool.active ? "active" : ""}
            onClick={tool.action}
          >
            {tool.label}
          </button>
        ))}
      </div>

      <EditorContent editor={editor} />

      <div className={`post-character-count ${count > 2000 ? "over-limit" : ""}`}>
        {count} / 2000 characters
      </div>
    </div>
  );
}
