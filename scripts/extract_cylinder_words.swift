import Foundation
import PDFKit
let doc = PDFDocument(url: URL(fileURLWithPath:CommandLine.arguments[1]))!
let regex=try NSRegularExpression(pattern:"\\S+")
var pages:[[String:Any]]=[]
for n in 599...632 {
 let page=doc.page(at:n-1)!
 let s=page.string! as NSString
 var words:[[String:Any]]=[]
 for m in regex.matches(in:s as String,range:NSRange(location:0,length:s.length)) {
  let b=page.selection(for:m.range)!.bounds(for:page)
  words.append(["text":s.substring(with:m.range),"x":b.minX,"y":b.midY,"width":b.width,"height":b.height])
 }
 pages.append(["pdf_page":n,"words":words])
}
try JSONSerialization.data(withJSONObject:pages,options:[.sortedKeys]).write(to:URL(fileURLWithPath:CommandLine.arguments[2]))
print("Extracted \(pages.count) pages")
