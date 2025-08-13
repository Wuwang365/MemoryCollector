跑我们的方法

1、运行final_collector.py 获取应用启动阶段的访存集合

1.2、手动收集大模型的热点文件（见下面）

2、运行tools.py中的count_files 将大小文件分开

3、运行log\find_common_and_filter.py，分离出公共文件

4、运行fault_record.py获取排序

5、运行sort_files 对集合进行重新排序

6、运行push_files.py上传文件

跑预加载方法

1、运行final_collector.py 获取应用启动阶段的访存集合

1.2、手动收集大模型的热点文件（见下面）

2、运行tools.py中的count_files 将大小文件分开

3、运行log\find_common_and_filter.py，分离出公共文件

4、运行push_files.py上传文件



手动收集热点文件

1、安装Edge Gallery
https://github.com/google-ai-edge/gallery

2、下载AI chat中的Gemma int 4和Qwen q8

3、运行hand_collect.py，根据测试Gemma还是Qwen修改hand_harvest中的名称

4、脚本会自动打开edge gallery，人工点开模型，输入你好，输出完成后命令行任意键进入下一轮

5、连续操作十轮
