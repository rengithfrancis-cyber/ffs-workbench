import Foundation
import PDFKit
import AppKit
let args=CommandLine.arguments
let doc=PDFDocument(url:URL(fileURLWithPath:args[1]))!
let dir=URL(fileURLWithPath:args[2]);try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
for a in args.dropFirst(3) {
 let n=Int(a)!;let p=doc.page(at:n-1)!
 try (p.string ?? "").write(to:dir.appendingPathComponent("page-\(n).txt"),atomically:true,encoding:.utf8)
 let im=p.thumbnail(of:NSSize(width:1300,height:1800),for:.mediaBox)
 let rep=NSBitmapImageRep(data:im.tiffRepresentation!)!
 try rep.representation(using:.png,properties:[:])!.write(to:dir.appendingPathComponent("page-\(n).png"))
 print("rendered \(n)")
}
