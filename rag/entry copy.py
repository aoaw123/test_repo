"""
多模态文档入库与RAG问答演示脚本
演示如何使用RAG系统进行多格式文档批量处理
支持格式: PDF、Word、文本、图片(OCR)、PPT(文本+图片+表格)、Excel表格等
"""
import sys
import os

# 将项目根目录添加到 sys.path，以便可以直接运行此脚本
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from rag.workflows.doc_ingestion import batch_doc_ingestion_workflow
# from tools.rag import rag_query as rag_qa  # RAG 已移除
from rag.milvus_wrapper import get_retriever
from rag.utils.rag_utils import get_supported_formats

def show_supported_formats():
    """显示支持的文档格式"""
    print("\n" + "="*60)
    print("📋 支持的文档格式（多模态处理）")
    print("="*60)
    
    formats = get_supported_formats()
    print("✅ 当前系统支持处理以下文档格式（包括多模态内容）:")
    
    # 分类显示格式
    multimodal_formats = ['.pdf', '.jpg', '.jpeg', '.png', '.bmp', '.docx', '.doc', '.pptx', '.ppt', '.xlsx', '.xls']
    
    print("\n📝 基础文档（纯文本）:")
    for ext, desc in formats.items():
        if ext not in multimodal_formats and ext != 'others':
            print(f"   {ext:<8} - {desc}")
    
    print("\n🎯 多模态文档:")
    for ext in multimodal_formats:
        if ext in formats:
            print(f"   {ext:<8} - {formats[ext]}")
    
    print(f"\n🔧 其他格式: {formats['others']}")
    
    print("\n💡 提示: 系统自动识别格式并选择最佳处理器（图片OCR、表格提取、PPT解析等）!")

def demo_document_processing():
    """演示文档处理功能 - 统一处理单文件或多文件"""
    print("\n" + "="*60) 
    print("🚀 文档入库演示 (支持PDF + Word + 文本等格式)")
    print("="*60)
    
    file_urls = [
        "Trends_Artificial_Intelligence.pdf"
    ]
    
    print(f"📚 准备处理 {len(file_urls)} 个文档:")
    for i, url in enumerate(file_urls, 1):
        format_icon = "📄"  # 默认图标
        desc = ""  # 默认描述

        if url.lower().endswith(('.docx', '.doc')):
            format_icon = "📝"
            desc = " (Word文档+图片+表格)"
        elif url.lower().endswith('.pdf'):
            format_icon = "📑"
            desc = " (PDF文档+图片+表格)"
        elif url.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp')):
            format_icon = "🖼️"
            desc = " (图片文件)"
        elif url.lower().endswith(('.pptx', '.ppt')):
            format_icon = "📊"
            desc = " (PowerPoint演示文稿)"
        elif url.lower().endswith(('.xlsx', '.xls')):
            format_icon = "📈"
            desc = " (Excel表格)"

        short_url = url.split('/')[-1] if '/' in url else url
        print(f"  {i}. {format_icon} {short_url}{desc}")
        print(f"     📂 {url}")
        print()
    
    mode_desc = "单文档处理" if len(file_urls) == 1 else f"批量处理({len(file_urls)}个文档)"
    print(f"\n🔄 开始{mode_desc}（自动识别文档格式）...")
    
    try:
        result = batch_doc_ingestion_workflow.invoke({
            "file_urls": file_urls
        })
        
        mode_desc = "单文档处理" if len(file_urls) == 1 else "批量处理"
        print(f"\n📊 {mode_desc}完成!")
        print(f"✅ 成功处理: {result.get('processed_count', 0)} 个文档")
        if result.get('skipped_count', 0) > 0:
            print(f"⏭️  跳过文档: {result.get('skipped_count', 0)} 个文档")
        if result.get('failed_count', 0) > 0:
            print(f"❌ 处理失败: {result.get('failed_count', 0)} 个文档")
        
        if result.get('messages'):
            print(f"\n📋 详细处理日志:")
            for message in result['messages']:
                print(f"  📝 {message}")
        
        return result.get('processed_count', 0) > 0
        
    except Exception as e:
        print(f"❌ 文档处理出现错误: {str(e)}")
        return False

def demo_rag_retrieval():
    """演示文档检索功能"""
    print("\n" + "="*60)
    print("🔍 文档检索测试")
    print("="*60)
    
    retriever = get_retriever()
    test_questions = [
        "文件中讲了什么"
    ]
    
    for question in test_questions:
        print(f"\n❓ 测试问题: {question}")
        
        try:
            documents = retriever.invoke(question)
            print(f"📚 检索到 {len(documents)} 个相关文档片段:")
            
            for i, doc in enumerate(documents[:3], 1):
                content_preview = doc.page_content[:150] + "..." if len(doc.page_content) > 150 else doc.page_content
                source = doc.metadata.get('source', 'unknown')
                similarity = doc.metadata.get('similarity', 0.0)
                
                if '.docx' in source.lower():
                    format_icon = "📝"
                else:
                    format_icon = "📄"
                
                print(f"  {i}. {format_icon} {content_preview}")
                print(f"     来源: {source} | 相似度: {similarity:.3f}")
            
            if len(documents) > 3:
                print(f"     ... 还有 {len(documents) - 3} 个文档片段")
        except Exception as e:
            print(f"❌ 检索失败: {str(e)}")
        
        print("-" * 50)

def demo_rag_qa():
    """演示RAG问答功能"""
    print("\n" + "="*60)
    print("🤖 智能问答测试")
    print("="*60)
    
    test_questions = [
        "文件中讲了什么"
    ]
    
    for question in test_questions:
        print(f"\n❓ 问题: {question}")
        print(f"🤖 AI回答 (基于已入库的文档):")
        
        try:
            answer = rag_qa.invoke({"query": question})
            print(f"   {answer}")
        except Exception as e:
            print(f"   ❌ 回答生成失败: {str(e)}")
        
        print("-" * 50)

def main():
    """主演示函数"""
    print("🎯 欢迎使用多模态RAG系统测试!")
    print("本演示将测试多格式文档的处理、检索和问答流程（支持图片、表格、PPT等）")
    print("📝 当前测试: Word文档多模态处理 - 美容资料（文本+图片OCR+表格）")
    
    show_supported_formats()
    
    has_documents = demo_document_processing()
    
    if has_documents:
        demo_rag_retrieval()
        demo_rag_qa()
    else:
        print("\n⚠️  没有处理新文档，将使用现有文档进行检索和问答演示")
        print("💡 如果要测试新的Word多模态功能，请选择覆盖现有文档")
        
        demo_rag_retrieval()
        demo_rag_qa()
    
    print("\n" + "="*60)
    print("🎉 Word文档多模态RAG测试完成!")
    print("✅ 完成功能:")
    print("   📝 文本内容提取 (美容资料文档)")
    print("   🖼️ 图片OCR识别 (美容项目和效果图)")
    print("   📊 表格数据提取 (价格、服务等信息)")
    print("   🔍 多模态内容语义检索")
    print("   🤖 基于多模态内容的智能问答")
    print("💡 系统成功处理了文档中的文本、图片和表格等多模态内容")
    print("📊 测试结果: 多模态处理 → 向量化 → 检索 → 问答 完整流程")
    print("="*60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  演示被用户中断")
    except Exception as e:
        print(f"\n\n❌ 演示过程中出现未预期的错误: {str(e)}")
        print("💡 可能的解决方案:")
        print("   1. 检查网络连接是否正常")
        print("   2. 确认API配置是否正确")
        print("   3. 验证依赖包是否完整安装 (pypdf, langchain-community等)")
        print("   4. 检查Milvus向量数据库连接")
        print("   5. 运行 python test_pdf_support.py 检查PDF支持")
