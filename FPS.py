#!/usr/bin/env python3
"""
FPS型号修改器 - XN FPS TOOL
选择1后输入设备型号，修改UEXP文件中同等长度的单个值
修改完成后按回车返回菜单
"""

import os
import re
import sys
import shutil
import time
import threading
from datetime import datetime

class FPSModelModifier:
    def __init__(self):
        """初始化修改器"""
        # 基础目录
        self.base_dir = "/storage/emulated/0/Download"
        
        # 文件夹结构
        self.main_folder = "析安_PUBGM_120FPS"
        self.input_folder = "120FPS_UEXP"
        self.output_folder = "修改输出"
        
        # 完整路径
        self.main_path = os.path.join(self.base_dir, self.main_folder)
        self.input_path = os.path.join(self.main_path, self.input_folder)
        self.output_path = os.path.join(self.main_path, self.output_folder)
        
        # 创建文件夹
        self.create_folders()
    
    def create_folders(self):
        """创建文件夹结构"""
        self.log("📁 正在创建文件夹结构...", "info")
        
        folders = [self.main_path, self.input_path, self.output_path]
        
        for folder in folders:
            if not os.path.exists(folder):
                try:
                    os.makedirs(folder, exist_ok=True)
                    self.log(f"  ✅ 创建文件夹: {folder}", "success")
                except Exception as e:
                    self.log(f"  ❌ 创建文件夹失败: {folder}", "error")
                    self.log(f"    错误: {e}", "error")
                    return False
            else:
                self.log(f"  📂 文件夹已存在: {folder}", "info")
        
        return True
    
    def log(self, message, msg_type="info"):
        """记录日志"""
        colors = {
            "success": "\033[92m",  # 绿色
            "error": "\033[91m",    # 红色
            "warning": "\033[93m",  # 黄色
            "info": "\033[94m",     # 蓝色
            "system": "\033[95m",   # 紫色
            "reset": "\033[0m"      # 重置
        }
        
        icons = {
            "success": "✅",
            "error": "❌",
            "warning": "⚠️",
            "info": "ℹ️",
            "system": "⚙️",
            "progress": "🔄",
            "file": "📄",
            "folder": "📁"
        }
        
        color = colors.get(msg_type, colors["info"])
        icon = icons.get(msg_type, " ")
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"{color}[{timestamp}] {icon} {message}{colors['reset']}")
    
    def check_uexp_files(self):
        """检查输入文件夹中是否有UEXP文件"""
        if not os.path.exists(self.input_path):
            self.log(f"输入文件夹不存在: {self.input_path}", "error")
            return False, []
        
        # 查找所有UEXP文件
        uexp_files = []
        for item in os.listdir(self.input_path):
            if item.lower().endswith('.uexp'):
                uexp_files.append(os.path.join(self.input_path, item))
        
        return len(uexp_files) > 0, uexp_files
    
    def extract_all_strings(self, content_bytes):
        """从字节内容中提取所有可能的字符串"""
        strings = []
        
        # 方法1: 提取ASCII字符串
        current_string = b""
        for i, byte in enumerate(content_bytes):
            # ASCII字符范围 (32-126) 包括空格、字母、数字和标点符号
            if 32 <= byte <= 126:
                current_string += bytes([byte])
            else:
                if len(current_string) >= 2:  # 至少2个字符的字符串
                    try:
                        string_value = current_string.decode('ascii', errors='ignore')
                        # 只保留看起来像设备型号的字符串
                        if (re.match(r'^[a-zA-Z0-9_\-\.]+$', string_value) and 
                            len(string_value) >= 2 and 
                            not string_value.isdigit()):  # 排除纯数字
                            strings.append({
                                'value': string_value,
                                'start': i - len(current_string),
                                'end': i,
                                'bytes': current_string,
                                'type': 'ascii'
                            })
                    except:
                        pass
                current_string = b""
        
        # 处理最后一个字符串
        if len(current_string) >= 2:
            try:
                string_value = current_string.decode('ascii', errors='ignore')
                if (re.match(r'^[a-zA-Z0-9_\-\.]+$', string_value) and 
                    len(string_value) >= 2 and 
                    not string_value.isdigit()):
                    strings.append({
                        'value': string_value,
                        'start': len(content_bytes) - len(current_string),
                        'end': len(content_bytes),
                        'bytes': current_string,
                        'type': 'ascii'
                    })
            except:
                pass
        
        # 方法2: 尝试UTF-8解码整个文件并查找模式
        try:
            text_content = content_bytes.decode('utf-8', errors='ignore')
            # 查找所有符合设备型号模式的字符串
            pattern = r'\b([a-zA-Z][a-zA-Z0-9_\-\.]{2,20})\b'
            matches = list(re.finditer(pattern, text_content))
            
            for match in matches:
                value = match.group(1)
                # 尝试找到这个字符串在字节中的位置
                try:
                    value_bytes = value.encode('utf-8')
                    position = text_content[:match.start()].encode('utf-8')
                    # 在字节中查找这个字符串
                    pos = content_bytes.find(value_bytes)
                    if pos != -1:
                        strings.append({
                            'value': value,
                            'start': pos,
                            'end': pos + len(value_bytes),
                            'bytes': value_bytes,
                            'type': 'utf8'
                        })
                except:
                    continue
        except:
            pass
        
        # 去重，按位置排序
        seen = set()
        unique_strings = []
        for s in strings:
            key = (s['start'], s['end'])
            if key not in seen:
                seen.add(key)
                unique_strings.append(s)
        
        # 按位置排序
        unique_strings.sort(key=lambda x: x['start'])
        
        return unique_strings
    
    def find_model_in_content_bytes(self, content_bytes, model_name):
        """在字节内容中查找与设备型号同等长度的值"""
        model_len = len(model_name)
        model_bytes = model_name.encode('utf-8', errors='ignore')
        
        self.log(f"搜索长度 {model_len} 的字符串: {model_name}", "info")
        
        # 提取所有字符串
        all_strings = self.extract_all_strings(content_bytes)
        
        self.log(f"文件中找到 {len(all_strings)} 个可能的字符串", "info")
        
        # 找出所有长度相等的值
        same_length_strings = []
        for string_info in all_strings:
            if len(string_info['value']) == model_len:
                same_length_strings.append(string_info)
        
        if not same_length_strings:
            self.log(f"未找到长度 {model_len} 的字符串", "warning")
            # 显示所有找到的字符串用于调试
            if all_strings:
                self.log(f"找到的字符串列表:", "info")
                for i, s in enumerate(all_strings[:10]):  # 只显示前10个
                    self.log(f"  [{i+1}] '{s['value']}' (长度: {len(s['value'])})", "info")
                if len(all_strings) > 10:
                    self.log(f"  ... 还有 {len(all_strings) - 10} 个", "info")
            return False, None, -1, None
        
        self.log(f"找到 {len(same_length_strings)} 个长度匹配的字符串", "success")
        
        # 如果有多个长度匹配的字符串，选择看起来最像设备型号的那个
        # 优先选择包含字母和数字混合的字符串
        best_match = None
        
        for string_info in same_length_strings:
            value = string_info['value']
            
            # 评分系统：字符串看起来越像设备型号，得分越高
            score = 0
            
            # 包含大写字母加分
            if any(c.isupper() for c in value):
                score += 2
            
            # 包含数字加分
            if any(c.isdigit() for c in value):
                score += 1
            
            # 包含下划线或连字符加分（常见于设备型号）
            if '_' in value or '-' in value:
                score += 1
            
            # 以字母开头加分
            if value and value[0].isalpha():
                score += 3
            
            # 如果包含常见的设备品牌前缀，大幅加分
            common_prefixes = ['Xiaomi', 'Samsung', 'Redmi', 'Vivo', 'Oppo', 'Realme', 
                              'OnePlus', 'Google', 'Apple', 'ASUS', 'HUAWEI', 'Honor']
            for prefix in common_prefixes:
                if value.startswith(prefix):
                    score += 5
                    break
            
            if best_match is None or score > best_match['score']:
                best_match = {
                    'info': string_info,
                    'score': score
                }
        
        if best_match:
            self.log(f"选择最佳匹配: '{best_match['info']['value']}' (得分: {best_match['score']})", "success")
            string_info = best_match['info']
            return True, string_info['value'], string_info['start'], string_info['bytes']
        else:
            # 如果没有评分最高的，返回第一个
            first_match = same_length_strings[0]
            self.log(f"使用第一个匹配: '{first_match['value']}'", "info")
            return True, first_match['value'], first_match['start'], first_match['bytes']
    
    def modify_single_match(self, uexp_file, model_name):
        """修改单个UEXP文件中的一个匹配值"""
        filename = os.path.basename(uexp_file)
        self.log(f"处理文件: {filename}", "file")
        
        try:
            # 以二进制模式读取文件
            with open(uexp_file, 'rb') as f:
                content_bytes = f.read()
            
            # 在二进制内容中查找与设备型号同等长度的值
            found, old_value, position, old_bytes = self.find_model_in_content_bytes(content_bytes, model_name)
            
            if not found:
                self.log(f"未找到长度 {len(model_name)} 的值", "error")
                return False, None, None, filename
            
            self.log(f"找到匹配值: '{old_value}' (位置: {position}, 字节长度: {len(old_bytes)})", "success")
            
            # 如果值已经相同，无需修改
            if old_value == model_name:
                self.log(f"值已匹配，无需修改", "info")
                return True, old_value, model_name, filename
            
            # 转换为字节并确保长度匹配
            new_bytes = model_name.encode('utf-8', errors='ignore')
            
            # 确保新旧字节长度相同
            if len(new_bytes) != len(old_bytes):
                self.log(f"字节长度不匹配: 旧{len(old_bytes)}字节 vs 新{len(new_bytes)}字节", "warning")
                if len(new_bytes) < len(old_bytes):
                    # 在末尾添加空格
                    padding_len = len(old_bytes) - len(new_bytes)
                    new_bytes = new_bytes + b' ' * padding_len
                    self.log(f"添加 {padding_len} 个空格填充", "info")
                else:
                    # 截断
                    new_bytes = new_bytes[:len(old_bytes)]
                    self.log(f"截断为 {len(old_bytes)} 字节", "info")
            
            # 执行修改（二进制方式）
            new_content_bytes = (
                content_bytes[:position] + 
                new_bytes + 
                content_bytes[position + len(old_bytes):]
            )
            
            # 保存到输出文件夹
            output_path = os.path.join(self.output_path, filename)
            
            try:
                with open(output_path, 'wb') as f:
                    f.write(new_content_bytes)
                
                # 检查修改是否成功
                with open(output_path, 'rb') as f:
                    modified_bytes = f.read()
                
                # 验证修改
                modified_part = modified_bytes[position:position + len(new_bytes)]
                if modified_part == new_bytes:
                    new_value_decoded = new_bytes.decode('utf-8', errors='ignore').strip()
                    self.log(f"修改成功: '{old_value}' → '{new_value_decoded}'", "success")
                    self.log(f"已保存到: {output_path}", "info")
                    return True, old_value, new_value_decoded, filename
                else:
                    self.log("修改验证失败", "error")
                    return False, old_value, model_name, filename
                
            except Exception as e:
                self.log(f"保存失败: {e}", "error")
                return False, old_value, model_name, filename
                
        except Exception as e:
            self.log(f"处理文件失败: {e}", "error")
            return False, None, None, filename
    
    def process_model_modification(self, model_name):
        """处理设备型号修改"""
        self.log("=" * 60, "system")
        self.log("🎮 XN FPS TOOL - 120FPS 修改器", "system")
        self.log("=" * 60, "system")
        
        if not model_name:
            self.log("设备型号不能为空", "error")
            return False, "设备型号不能为空"
        
        model_len = len(model_name)
        self.log(f"设备型号: {model_name}", "info")
        self.log(f"型号长度: {model_len}", "info")
        self.log(f"输入文件夹: {self.input_path}", "info")
        self.log(f"输出文件夹: {self.output_path}", "info")
        
        # 检查是否有UEXP文件
        has_uexp, uexp_files = self.check_uexp_files()
        
        if not has_uexp:
            error_msg = f"没有要修改的UEXP文件\n请将UEXP文件放入: {self.input_path}"
            self.log(error_msg, "error")
            return False, error_msg
        
        self.log(f"找到 {len(uexp_files)} 个UEXP文件", "success")
        
        # 处理每个UEXP文件
        modified_count = 0
        total_files = len(uexp_files)
        results = []
        
        for i, uexp_file in enumerate(uexp_files):
            # 显示进度
            progress = int((i + 1) / total_files * 100)
            bar_length = 30
            filled_length = int(bar_length * progress // 100)
            bar = '█' * filled_length + '░' * (bar_length - filled_length)
            print(f"\033[96m[{bar}] {progress}% ({i+1}/{total_files})\033[0m", end='\r')
            
            success, old_value, new_value, filename = self.modify_single_match(uexp_file, model_name)
            
            result = {
                'filename': filename,
                'success': success,
                'old_value': old_value,
                'new_value': new_value,
                'modified': success and old_value != new_value
            }
            results.append(result)
            
            if result['modified']:
                modified_count += 1
        
        # 清空进度条行
        print(" " * 80, end='\r')
        
        # 显示结果
        self.log("=" * 60, "system")
        self.log("📊 处理结果汇总:", "system")
        self.log(f"总UEXP文件数: {total_files}", "info")
        self.log(f"成功修改: {modified_count} 个文件", "success")
        self.log(f"目标型号: {model_name}", "info")
        self.log(f"输出目录: {self.output_path}", "info")
        self.log("=" * 60, "system")
        
        # 显示每个文件的详细结果
        if total_files <= 10:
            self.log("📋 详细结果:", "info")
            for i, result in enumerate(results):
                status = "✅ 已修改" if result['modified'] else "ℹ️ 已匹配" if result['success'] else "❌ 失败"
                self.log(f"  {i+1}. {result['filename']}: {status}", 
                        "success" if result['modified'] else "info" if result['success'] else "error")
                if result['success'] and result['old_value']:
                    self.log(f"     旧值: '{result['old_value']}' → 新值: '{result['new_value']}'", "info")
        
        if modified_count == 0:
            msg = "没有需要修改的内容"
            self.log(msg, "info")
            return True, msg
        else:
            success_msg = f"修改完成! 已修改 {modified_count}/{total_files} 个文件"
            self.log(success_msg, "success")
            return True, success_msg
    
    def show_folders(self):
        """显示文件夹位置"""
        self.log("文件夹位置:", "folder")
        self.log(f"主文件夹: {self.main_path}", "info")
        self.log(f"输入文件夹: {self.input_path}", "info")
        self.log(f"输出文件夹: {self.output_path}", "info")
        
        # 检查输入文件夹中的文件
        if os.path.exists(self.input_path):
            files = [f for f in os.listdir(self.input_path) if os.path.isfile(os.path.join(self.input_path, f))]
            uexp_files = [f for f in files if f.lower().endswith('.uexp')]
            
            self.log("输入文件夹状态:", "folder")
            self.log(f"总文件数: {len(files)}", "info")
            self.log(f"UEXP文件数: {len(uexp_files)}", "info")
            
            if uexp_files:
                self.log("UEXP文件列表:", "file")
                for i, f in enumerate(uexp_files[:10]):  # 最多显示10个
                    self.log(f"  [{i+1}] {f}", "info")
                if len(uexp_files) > 10:
                    self.log(f"  ... 还有 {len(uexp_files) - 10} 个", "info")
            else:
                self.log("没有找到UEXP文件", "warning")
        else:
            self.log("输入文件夹不存在", "error")

class XN_FPS_TOOL:
    """XN FPS TOOL 命令行界面"""
    def __init__(self):
        self.modifier = FPSModelModifier()
        self.running = True
        
    def clear_screen(self):
        """清屏"""
        os.system('clear' if os.name != 'nt' else 'cls')
    
    def print_banner(self):
        """打印横幅"""
        banner = """
\033[96m██╗  ██╗███╗   ██╗    ███████╗██████╗ ███████╗
╚██╗██╔╝████╗  ██║    ██╔════╝██╔══██╗██╔════╝
 ╚███╔╝ ██╔██╗ ██║    █████╗  ██████╔╝███████╗
 ██╔██╗ ██║╚██╗██║    ██╔══╝  ██╔═══╝ ╚════██║
██╔╝ ██╗██║ ╚████║    ██╗     ██║     ███████║
╚═╝  ╚═╝╚═╝  ╚═══╝    ╚═╝     ╚═╝     ╚══════╝\033[94m


        """
        print(banner)
        
    def print_menu(self):
        """打印菜单"""
        print("\033[93m=============================================================")
        print("                     XN FPS TOOL")
        print("=============================================================")
        print("\033[97m  1.  120FPS自动\033[93m")
        print("\033[97m  2.  检查文件夹和文件\033[93m")
        print("\033[97m  3.  显示帮助信息\033[93m")
        print("\033[97m  4.  设置选项\033[93m")
        print("\033[97m  5.  退出程序\033[93m")
        print("=============================================================\033[93m")
        print()
    
    def print_help(self):
        """打印帮助信息"""
        self.clear_screen()
        print("\033[94m=============================================================")
        print("                     帮助信息")
        print("=============================================================")
        print("  📋 使用说明:")
        print("  1. 将需要修改的UEXP文件放入:")
        print(f"     \033[93m{self.modifier.input_path}\033[94m")
        print("  2. 选择菜单选项1，输入设备型号")
        print("  3. 程序会自动修改UEXP文件")
        print("  4. 修改后的文件保存在:")
        print(f"     \033[93m{self.modifier.output_path}\033[94m")
        print()
        print("  📝 注意事项:")
        print("  • 只修改第一个与设备型号长度相同的值")
        print("  • 确保输入正确的设备型号")
        print("  • 建议备份原始文件")
        print("  • 支持多种设备型号格式")
        print("    如: V2046A, Xiaomi12, Samsung_S23")
        print("=============================================================\033[0m")
        print()
        input("\033[93m按回车键返回主菜单...\033[0m")
    
    def show_settings(self):
        """显示设置选项"""
        self.clear_screen()
        print("\033[94m=============================================================")
        print("                     设置选项")
        print("=============================================================")
        print("  📋 当前设置:")
        print(f"  主文件夹: \033[93m{self.modifier.main_path}\033[94m")
        print(f"  输入文件夹: \033[93m{self.modifier.input_path}\033[94m")
        print(f"  输出文件夹: \033[93m{self.modifier.output_path}\033[94m")
        print()
        print("  ⚙️ 可用选项:")
        print("  1. 更改输入文件夹")
        print("  2. 更改输出文件夹")
        print("  3. 重置所有设置")
        print("  4. 返回主菜单")
        print("=============================================================\033[0m")
        print()
        
        choice = input("\033[92m请选择 (1-4): \033[0m").strip()
        
        if choice == "1":
            new_path = input("\033[96m请输入新的输入文件夹路径: \033[0m").strip()
            if new_path and os.path.exists(new_path):
                self.modifier.input_path = new_path
                self.modifier.log(f"输入文件夹已更改为: {new_path}", "success")
            else:
                self.modifier.log("路径无效或不存在", "error")
            time.sleep(2)
            self.show_settings()
        elif choice == "2":
            new_path = input("\033[96m请输入新的输出文件夹路径: \033[0m").strip()
            if new_path:
                self.modifier.output_path = new_path
                os.makedirs(new_path, exist_ok=True)
                self.modifier.log(f"输出文件夹已更改为: {new_path}", "success")
            else:
                self.modifier.log("路径无效", "error")
            time.sleep(2)
            self.show_settings()
        elif choice == "3":
            # 重新初始化
            self.modifier = FPSModelModifier()
            self.modifier.log("设置已重置", "success")
            time.sleep(2)
            self.show_settings()
        elif choice == "4":
            return
        else:
            print("\033[91m❌ 无效选择！\033[0m")
            time.sleep(1)
            self.show_settings()
    
    def start_modification(self):
        """开始修改"""
        self.clear_screen()
        print("\033[94m=============================================================")
        print("                   设备型号修改")
        print("=============================================================")
        print("  📱 请输入设备型号 (例如: V2046A)")
        print("  📝 支持的格式: 字母、数字、下划线、短横线、点号")
        print("=============================================================\033[0m")
        print()
        
        model_name = input("\033[96m设备型号: \033[0m").strip()
        
        if not model_name:
            print("\033[91m❌ 设备型号不能为空！\033[0m")
            time.sleep(2)
            return
        
        # 验证设备型号格式
        if not re.match(r'^[a-zA-Z0-9_\-\.]+$', model_name):
            print("\033[91m❌ 设备型号只能包含字母、数字、下划线、短横线和点号！\033[0m")
            time.sleep(2)
            return
        
        print()
        print("\033[93m🔄 正在处理，请稍候...\033[0m")
        print()
        
        # 执行修改
        success, result = self.modifier.process_model_modification(model_name)
        
        print()
        if success:
            print("\033[92m✅ 操作完成！\033[0m")
        else:
            print("\033[91m❌ 操作失败！\033[0m")
        
        print()
        input("\033[93m按回车键返回主菜单...\033[0m")
    
    def check_files(self):
        """检查文件"""
        self.clear_screen()
        print("\033[94m=============================================================")
        print("                   文件检查")
        print("=============================================================\033[0m")
        
        self.modifier.show_folders()
        
        print()
        input("\033[93m按回车键返回主菜单...\033[0m")
    
    def run(self):
        """运行主程序"""
        while self.running:
            self.clear_screen()
            self.print_banner()
            self.print_menu()
            
            choice = input("\033[92m请选择 (1-5): \033[0m").strip()
            
            if choice == "1":
                self.start_modification()
            elif choice == "2":
                self.check_files()
            elif choice == "3":
                self.print_help()
            elif choice == "4":
                self.show_settings()
            elif choice == "5":
                self.clear_screen()
                print("\033[95m=============================================================")
                print("              感谢使用 XN FPS TOOL")
                print("                     再见 👋")
                print("=============================================================\033[0m")
                print()
                break
            else:
                print("\033[91m❌ 无效选择，请重新输入！\033[0m")
                time.sleep(1)

def main():
    """主函数"""
    print("\033[94m正在启动 XN FPS TOOL...\033[0m")
    time.sleep(1)
    
    # 检查Termux环境
    if os.path.exists('/data/data/com.termux/files/home'):
        print("\033[92m✅ 检测到Termux环境\033[0m")
    
    # 检查存储权限
    if not os.path.exists('/storage/emulated/0'):
        print("\033[91m❌ 请先运行: termux-setup-storage")
        print("   以获取存储权限\033[0m")
        return
    
    try:
        # 启动 XN FPS TOOL
        tool = XN_FPS_TOOL()
        tool.run()
    except KeyboardInterrupt:
        print("\n\033[93m\n程序被用户中断，再见！👋\033[0m")
    except Exception as e:
        print(f"\033[91m❌ 发生错误: {e}\033[0m")

if __name__ == "__main__":
    # 检查命令行参数
    if len(sys.argv) > 1:
        if sys.argv[1] == "--help":
            print("\033[94mXN FPS TOOL - FPS 设备型号修改器\033[0m")
            print("\033[92m用法:")
            print("  python FPS.py           # 启动工具")
            print("  python FPS.py --help    # 显示帮助")
            print("  python FPS.py --version # 显示版本\033[0m")
        elif sys.argv[1] == "--version":
            print("\033[94mXN FPS TOOL v2.1.0\033[0m")
            print("\033[92mFPS 设备型号修改器\033[0m")
            print("\033[93m优化版 - 120FPS 配置文件修改工具\033[0m")
            print("\033[90m版权所有 © 2024 析安技术\033[0m")
        else:
            print("\033[91m未知参数，使用 --help 查看帮助\033[0m")
    else:
        # 直接启动
        main()