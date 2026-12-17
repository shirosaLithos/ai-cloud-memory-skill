# 对话操作协议

智能体以 UTF-8 将一个 JSON 对象从标准输入交给 `python -B -X utf8 scripts/app.py --agent`。每次保持相同 --root 和模式选项。只解析最后一行 JSON 作为结果，不向用户展示中间数据。失败时读取原因，不盲重试。首次无库会生成空白库。--local 明确切换仅本地，--demo 使用隔离的模拟库。可用 --seed PATH 首次导入已授权的旧版 memory-local.json，已有库拒绝覆盖。脚本仅在 --access read 或 write 且操作需要访问 GitHub 时联网，写入需要 write。

1. `{"op":"inspect"}` 获取 rev、config、localOnly、count、cli 等摘要。其余操作附上当前 rev。仅在需要处理内容时使用 `{"op":"status"}` 读取完整 data。保持 data 的 config、items、localOnly 三个字段。写操作后沿用返回的新 rev。
2. `{"op":"account","rev":"…"}` 识别登录名。遇仅本地标记时，只有用户明确切回云端才先将 localOnly 改为 false。用 save 写入确认的 owner 和 repo。保存时传 `{"op":"save","rev":"…","data":完整本地对象}`，从当前版本增量修改，不丢弃其他条目。items 每条含 text、group、source、date，group 从 0 到 5 分别对应基本背景、常用环境、进行中的项目、学习和写作、文件和视觉、操作与排查。source 为真实平台或本人，date 为 YYYY-MM-DD。默认 daily 为 null。
3. 读取已有库用 refresh。明确批准新建才发 `{"op":"create","rev":"…","confirm":"OWNER/REPO"}`。操作结果 cloud 含 label、rev、items，核对目标。演示库直接从 status 取得 cloud。GitHub 读写失败时核查实际状态，保留本地版本。
4. 先发 `{"op":"preview","rev":"本地版本","snapshot":"云端版本","actions":[[0,1,1]]}`。actions 每组为零起始本地下标、云端下标、处理方式。匹配的两条中，1 用云端覆盖本地，2 用本地覆盖云端，3 两侧都保留两条。只有单侧记录时缺失下标写 -1，1 复制到缺失侧，2 从原侧移除。未选择项省略。必须按用户指定的具体条目核对，不能只凭下标猜测。用户批准后，将同一请求 op 改为 apply，加入上一步返回的 review。版本不变才可执行。预演会重读快照，没有变更就不提交。
5. history 返回最近 30 个本地旧版本。restore 需要对应 id 和 rev，先告知会替换当前本地条目，核实范围。可用 status 再次核对本地。所有版本和同步前备份保存在本机，删除当前记录不会清空历史。
