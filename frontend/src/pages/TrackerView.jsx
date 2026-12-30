import React, { useState, useEffect } from 'react';
import ReactECharts from 'echarts-for-react';
import { Input, Button, Card, Row, Col, message, Spin, Upload, Tag, Space, Divider } from 'antd';
import { UploadOutlined } from '@ant-design/icons';
import axios from 'axios';

const API_BASE = '/api/v1';

const TrackerView = () => {
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] });
  const [trackingPath, setTrackingPath] = useState([]);
  const [selectedNode, setSelectedNode] = useState('');
  const [loading, setLoading] = useState(false);
  const [importLoading, setImportLoading] = useState(false);
  const [importStatus, setImportStatus] = useState(null);

  // 检查导入状态
  useEffect(() => {
    const checkStatus = async () => {
      try {
        const res = await axios.get(`${API_BASE}/import/status`);
        setImportStatus(res.data);
      } catch {
        // 忽略，后端未启动时不报错
      }
    };
    checkStatus();
  }, []);

  // 处理 CSV 文件上传
  const handleUpload = async (file) => {
    setImportLoading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await axios.post(`${API_BASE}/import`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      message.success(`导入成功：${res.data.tx_count} 条交易，${res.data.node_count} 个节点`);
      setImportStatus(res.data);
    } catch (error) {
      const detail = error.response?.data?.detail || error.message;
      message.error(`导入失败: ${detail}`);
    } finally {
      setImportLoading(false);
    }
    return false;
  };

  // 处理追踪按钮点击
  const handleTrack = async () => {
    if (!selectedNode) {
      message.error('请输入起始节点 ID');
      return;
    }

    setLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/track`, {
        start_node: selectedNode,
        time_window: 5
      });

      const data = res.data;
      const pathNodeIds = data.path.map(p => p.node_id);
      setTrackingPath(pathNodeIds);
      setGraphData(data.visualization_data);

      message.success(`追踪成功，路径长度 ${data.path.length} 跳`);
    } catch (error) {
      const detail = error.response?.data?.detail || error.message;
      message.error(`追踪失败: ${detail}`);
    } finally {
      setLoading(false);
    }
  };

  // 生成图的配置
  const getGraphOption = () => {
    const nodes = graphData.nodes.map(node => {
      const color = node.crp > 0.7 ? '#ff4d4f' : node.crp > 0.4 ? '#fa8c16' : '#52c41a';
      const size = 20 + node.crp * 20;

      return {
        id: node.id,
        name: node.name,
        symbolSize: size,
        itemStyle: {
          color: trackingPath.includes(node.id) ? '#1890ff' : color
        },
        label: {
          show: true,
          formatter: node.name
        }
      };
    });

    const edges = graphData.edges.map(edge => {
      const isInPath = trackingPath.length > 1 &&
        trackingPath.some((node, index) =>
          index < trackingPath.length - 1 &&
          node === edge.source &&
          trackingPath[index + 1] === edge.target
        );

      return {
        source: edge.source,
        target: edge.target,
        value: edge.amount,
        lineStyle: {
          width: edge.probability * 10,
          color: isInPath ? '#1890ff' : '#999'
        },
        label: {
          show: edge.amount > 1000,
          formatter: '$' + edge.amount
        }
      };
    });

    return {
      title: {
        text: '资金追踪视图',
        subtext: '节点大小代表综合风险势能，边的粗细代表转移概率',
        top: 'bottom',
        left: 'center'
      },
      tooltip: {
        trigger: 'item',
        formatter: '{b}: {c}'
      },
      animationDurationUpdate: 1500,
      animationEasingUpdate: 'quinticInOut',
      series: [
        {
          type: 'graph',
          layout: 'force',
          data: nodes,
          links: edges,
          roam: true,
          label: {
            show: true
          },
          lineStyle: {
            color: 'source',
            curveness: 0.3
          },
          force: { repulsion: 300, edgeLength: [80, 150] },
          emphasis: {
            focus: 'adjacency',
            lineStyle: { width: 8 }
          }
        }
      ]
    };
  };

  return (
    <div style={{ padding: '20px' }}>
      <h1 style={{ textAlign: 'center', marginBottom: '30px' }}>资金追踪视图</h1>

      <Card title="数据导入与追踪" style={{ marginBottom: '20px' }}>
        <Row gutter={16}>
          <Col span={10}>
            <Space direction="vertical">
              <div>
                <strong>步骤 1：导入交易数据</strong>
                <p style={{ color: '#888', fontSize: 12, marginTop: 4 }}>
                  CSV 格式：from_address, to_address, amount, timestamp
                </p>
              </div>
              <Upload
                accept=".csv"
                showUploadList={false}
                beforeUpload={handleUpload}
              >
                <Button icon={<UploadOutlined />} loading={importLoading}>
                  上传 CSV 文件
                </Button>
              </Upload>
              {importStatus && (
                <Space size="small" wrap>
                  <Tag color={importStatus.status === 'ready' ? 'green' : 'orange'}>
                    {importStatus.status === 'ready' ? `已导入 ${importStatus.tx_count} 条交易` : '使用模拟数据'}
                  </Tag>
                  {importStatus.node_count && (
                    <Tag>节点 {importStatus.node_count}</Tag>
                  )}
                  {importStatus.edge_count && (
                    <Tag>边 {importStatus.edge_count}</Tag>
                  )}
                </Space>
              )}
            </Space>
          </Col>
          <Divider type="vertical" style={{ height: 'auto' }} />
          <Col span={10}>
            <Space direction="vertical">
              <div>
                <strong>步骤 2：输入起始节点并追踪</strong>
              </div>
              <Space.Compact>
                <Input
                  placeholder="例如 user_0 或 0x1234..."
                  value={selectedNode}
                  onChange={(e) => setSelectedNode(e.target.value)}
                  style={{ width: 240 }}
                />
                <Button type="primary" onClick={handleTrack} loading={loading}>
                  追踪
                </Button>
              </Space.Compact>
            </Space>
          </Col>
        </Row>
      </Card>

      <Row gutter={16}>
        <Col span={16}>
          <Card title="交易网络图">
            <Spin spinning={loading}>
              {graphData.nodes.length > 0 ? (
                <ReactECharts option={getGraphOption()} style={{ height: '600px' }} />
              ) : (
                <div style={{ height: '600px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
                  请先导入数据或输入起始节点进行追踪
                </div>
              )}
            </Spin>
            {trackingPath.length > 0 && (
              <div style={{ marginTop: '20px', padding: '10px', backgroundColor: '#f0f2f5' }}>
                <h4>追踪路径:</h4>
                <p>{trackingPath.join(' → ')}</p>
              </div>
            )}
          </Card>
        </Col>
        <Col span={8}>
          <Card title="节点信息">
            {trackingPath.length > 0 ? (
              <div>
                <p>路径上共 <strong>{trackingPath.length}</strong> 个节点</p>
                <p>使用综合风险势能（CRP）排序和贪心游走算法</p>
                <ul style={{ paddingLeft: '20px' }}>
                  <li>红色节点：高风险 (CRP &gt; 0.7)</li>
                  <li>橙色节点：中风险 (0.4 ~ 0.7)</li>
                  <li>绿色节点：低风险 (&lt; 0.4)</li>
                  <li>蓝色节点：当前追踪路径</li>
                </ul>
              </div>
            ) : (
              <p style={{ color: '#999' }}>追踪后显示路径节点的详细风险信息</p>
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default TrackerView;
