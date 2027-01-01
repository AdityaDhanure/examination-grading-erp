/** Print a clean document, independently of the ERP's grade-card print CSS. */
const printStyles = `
  @page { size: A4 portrait; margin: 12mm; }
  * { box-sizing: border-box; }
  body { font: 13px/1.45 Arial, sans-serif; margin: 0; color: #172b3f; background: #fff; }
  .ticket-print-toolbar { display:flex; gap:10px; align-items:center; padding:12px; background:#eaf0f6; }
  .ticket-print-toolbar button { padding:9px 16px; border:1px solid #8998a9; border-radius:5px; background:white; cursor:pointer; }
  .hall-ticket-document { max-width: 190mm; margin: 15px auto; padding: 18px; background: white; color: #172b3f; }
  .ticket-header { text-align:center; border-bottom: 2px solid #17324d; padding:8px 0 14px; }
  h2,h3,h4,p { margin: 5px 0; }
  h2 { font-size:22px; } h3 { font-size:17px; } h4 { font-size:14px; margin:15px 0 8px; }
  .ticket-details { display:grid; grid-template-columns: 1fr 1fr; gap:11px; margin:16px 0; }
  .ticket-details div { padding:8px 11px; border:1px solid #cbd5e1; border-radius:4px; min-width:0; }
  .ticket-details span { display:block; font-size:11px; color:#475569; }
  .ticket-details strong { display:block; overflow-wrap:anywhere; }
  table { border-collapse:collapse; width:100%; font-size:11px; }
  th,td { border:1px solid #b9c6d2; padding:7px; text-align:left; vertical-align:top; overflow-wrap:anywhere; }
  th { background:#e7eef5; font-weight:bold; }
  thead { display:table-header-group; } tr { break-inside:avoid; }
  .ticket-building { display:block; }
  .ticket-instructions { margin-top:16px; }
  .ticket-instructions ol { padding-left:22px; }
  .ticket-instructions li { margin:5px 0; }
  .ticket-footer { display:flex; justify-content:space-between; gap:20px; margin-top:24px; break-inside:avoid; }
  .ticket-disclaimer { color:#475569; font-size:10px; margin-top:22px; }
  .revoked-ticket { border:1px solid red; color:#991b1b; font-weight:bold; margin:12px 0; padding:8px; }
  @media print {
    .ticket-print-toolbar { display:none !important; }
    .hall-ticket-document { margin:0; padding:0; max-width:none; }
    body { print-color-adjust:exact; -webkit-print-color-adjust:exact; }
  }
`;

export function openHallTicketPrintView(article: HTMLElement) {
  const popup = window.open("", "_blank");
  if (!popup) {
    throw new Error("The print window was blocked. Allow pop-ups for this site, or use Download PDF.");
  }
  try {
    popup.opener = null;
    const doc = popup.document;
    doc.title = "Examination Hall Ticket";
    doc.documentElement.lang = "en";
    const style = doc.createElement("style");
    style.textContent = printStyles;
    doc.head.appendChild(style);

    const toolbar = doc.createElement("div");
    toolbar.className = "ticket-print-toolbar";
    const printButton = doc.createElement("button");
    printButton.textContent = "Print / Save PDF";
    printButton.addEventListener("click", () => popup.print());
    const closeButton = doc.createElement("button");
    closeButton.textContent = "Close";
    closeButton.addEventListener("click", () => popup.close());
    toolbar.append(printButton, closeButton);
    doc.body.replaceChildren(toolbar, doc.importNode(article, true));
    popup.focus();
    // Let the isolated document render before invoking the print dialog.
    popup.requestAnimationFrame(() => {
      popup.requestAnimationFrame(() => {
        if (!popup.closed) popup.print();
      });
    });
  } catch (error) {
    popup.close();
    throw error;
  }
}
