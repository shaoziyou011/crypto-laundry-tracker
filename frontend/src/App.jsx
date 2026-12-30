import React, { useState, useEffect } from 'react';
import ReactECharts from 'echarts-for-react';
import axios from 'axios';
import { Button, Input, Form, Card, Row, Col, message, Tabs } from 'antd';
import TrackerView from './pages/TrackerView';

function App() {
  const [transactions, setTransactions] = useState([]);
  const [paths, setPaths] = useState([]);
  const [anomalies, setAnomalies] = useState([]);
  const [form] = Form.useForm();

  // 加载示例数据
  useEffect(() => {
    // 这里可以从 API 加载数据
    const sampleData = [
      {
        from_address: '0x1234567890123456789012345678901234567890',
        to_address: '0xabcdef0123456789abcdef0123456789abcdef01',
        amount: 100.5,
        timestamp: '2024-01-01T10:00:00'
      },
      {
        from_address: '0xabcdef0123456789abcdef0123456789abcdef01',
        to_address: '0x9876543210987654321098765432109876543210',
        amount: 50.25,
        timestamp: '2024-01-01T10:30:00'
      },
      {
        from_address: '0x9876543210987654321098765432109876543210',
        to_address: '0x0987654321098765432109876543210987654321',
        amount: 75.75,
        timestamp: '2024-01-01T11:00:00'
      }
    ];
    setTransactions(sampleData);
  }, []);

  // 分析路径
  const handleAnalyzePath = async (values) => {
    try {
      const response = await axios.post('http://localhost:8000/api/analyze/path', values);
      setPaths(response.data.paths);
      message.success('路径分析完成');
    } catch (error) {
      message.error('路径分析失败');
      console.error(error);
    }
  };

  // 检测异常
  const handleDetectAnomalies = async () => {
    try {
      const response = await axios.get('http://localhost:8000/api/analyze/anomalies');
      setAnomalies(response.data.anomalies);
      message.success('异常检测完成');
    } catch (error) {
      message.error('异常检测失败');
      console.error(error);
    }
  };

  // 生成交易网络图
  const getNetworkOption = () => {
    const nodes = [];
    const edges = [];
    const addressSet = new Set();

    // 提取所有地址作为节点
    transactions.forEach(tx => {
      addressSet.add(tx.from_address);
      addressSet.add(tx.to_address);
    });

    // 创建节点
    Array.from(addressSet).forEach((address, index) => {
      nodes.push({
        id: address,
        name: address.substring(0, 8) + '...',
        symbolSize: 20
      });
    });

    // 创建边
    transactions.forEach(tx => {
      edges.push({
        source: tx.from_address,
        target: tx.to_address,
        value: tx.amount,
        label: {
          show: true,
          formatter: tx.amount.toString()
        }
      });
    });

    return {
      title: {
        text: '交易网络图',
        subtext: '基于示例数据',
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
          emphasis: {
            focus: 'adjacency',
            lineStyle: {
              width: 4
            }
          }
        }
      ]
    };
  };

  const { TabPane } = Tabs;

  return (
    <div className="App" style={{ padding: '20px' }}>
      <h1 style={{ textAlign: 'center', marginBottom: '30px' }}>CryptoLaundryTracker</h1>
      
      <Tabs defaultActiveKey="1">
        <TabPane tab="路径分析" key="1">
          <Row gutter={16}>
            <Col span={12}>
              <Card title="路径分析" style={{ marginBottom: '20px' }}>
                <Form form={form} onFinish={handleAnalyzePath}>
                  <Form.Item name="start_address" label="起始地址" rules={[{ required: true }]}>
                    <Input placeholder="输入起始地址" />
                  </Form.Item>
                  <Form.Item name="end_address" label="目标地址" rules={[{ required: true }]}>
                    <Input placeholder="输入目标地址" />
                  </Form.Item>
                  <Form.Item name="max_depth" label="最大深度" initialValue={10}>
                    <Input type="number" min={1} max={50} />
                  </Form.Item>
                  <Form.Item>
                    <Button type="primary" htmlType="submit">分析路径</Button>
                  </Form.Item>
                </Form>
                {paths.length > 0 && (
                  <div style={{ marginTop: '20px' }}>
                    <h4>分析结果:</h4>
                    <ul>
                      {paths.map((path, index) => (
                        <li key={index}>{path.join(' → ')}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </Card>
              
              <Card title="异常检测" style={{ marginBottom: '20px' }}>
                <Button type="primary" onClick={handleDetectAnomalies}>检测异常交易</Button>
                {anomalies.length > 0 && (
                  <div style={{ marginTop: '20px' }}>
                    <h4>异常交易:</h4>
                    <ul>
                      {anomalies.map((anomaly, index) => (
                        <li key={index}>
                          {anomaly.from_address} → {anomaly.to_address}: {anomaly.amount}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </Card>
            </Col>
            
            <Col span={12}>
              <Card title="交易网络图">
                <ReactECharts option={getNetworkOption()} style={{ height: '600px' }} />
              </Card>
            </Col>
          </Row>
        </TabPane>
        <TabPane tab="资金追踪" key="2">
          <TrackerView />
        </TabPane>
      </Tabs>
    </div>
  );
}

export default App;
