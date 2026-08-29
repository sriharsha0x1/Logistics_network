import { useMemo } from 'react';
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  type Node,
  type Edge,
} from 'reactflow';
import 'reactflow/dist/style.css';
import type { NetworkData } from '../api/client';

const LABEL_COLORS: Record<string, string> = {
  Hub: '#2563eb',
  City: '#64748b',
  Warehouse: '#0891b2',
  Carrier: '#7c3aed',
  Vehicle: '#d97706',
  Shipment: '#059669',
  Customer: '#dc2626',
  ProductCategory: '#db2777',
};

interface NetworkGraphProps {
  data: NetworkData;
}

export default function NetworkGraph({ data }: NetworkGraphProps) {
  const { nodes, edges } = useMemo(() => {
    const hubNodes = data.nodes.filter((n) => n.label === 'Hub');
    const otherNodes = data.nodes.filter((n) => n.label !== 'Hub');

    const flowNodes: Node[] = [
      ...hubNodes.map((n, i) => ({
        id: n.id,
        position: {
          x: 200 + (i % 4) * 220,
          y: 100 + Math.floor(i / 4) * 180,
        },
        data: { label: `${n.name}\n(${n.label})` },
        style: {
          background: LABEL_COLORS[n.label] || '#94a3b8',
          color: '#fff',
          border: '2px solid #fff',
          borderRadius: n.label === 'Hub' ? '8px' : '50%',
          padding: '8px 12px',
          fontSize: '11px',
          width: 140,
          textAlign: 'center' as const,
        },
      })),
      ...otherNodes.slice(0, 40).map((n, i) => ({
        id: n.id,
        position: {
          x: 50 + (i % 6) * 160,
          y: 400 + Math.floor(i / 6) * 100,
        },
        data: { label: n.name || n.id },
        style: {
          background: LABEL_COLORS[n.label] || '#94a3b8',
          color: '#fff',
          border: '1px solid #e2e8f0',
          borderRadius: '6px',
          padding: '4px 8px',
          fontSize: '10px',
          width: 120,
          textAlign: 'center' as const,
        },
      })),
    ];

    const nodeIds = new Set(flowNodes.map((n) => n.id));
    const flowEdges: Edge[] = data.edges
      .filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target))
      .slice(0, 80)
      .map((e) => ({
        id: e.id,
        source: e.source,
        target: e.target,
        label: e.type === 'CONNECTED_TO' ? `${e.risk_score}` : e.type,
        animated: e.type === 'MOVES_THROUGH',
        style: {
          stroke: e.type === 'CONNECTED_TO' ? '#94a3b8' : '#3b82f6',
          strokeWidth: e.type === 'CONNECTED_TO' ? 1.5 : 1,
        },
        labelStyle: { fontSize: 9, fill: '#64748b' },
      }));

    return { nodes: flowNodes, edges: flowEdges };
  }, [data]);

  if (nodes.length === 0) {
    return (
      <div className="h-[500px] flex items-center justify-center bg-slate-50 rounded-lg border">
        <p className="text-slate-500">No network data to display</p>
      </div>
    );
  }

  return (
    <div className="h-[600px] rounded-lg border border-slate-200 overflow-hidden bg-white">
      <ReactFlow nodes={nodes} edges={edges} fitView attributionPosition="bottom-left">
        <Background color="#e2e8f0" gap={20} />
        <Controls />
        <MiniMap nodeColor={(n) => (n.style?.background as string) || '#94a3b8'} />
      </ReactFlow>
    </div>
  );
}
