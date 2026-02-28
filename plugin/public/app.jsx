import React, { Component, Fragment } from 'React';

export default class KsaGrf17Panel extends Component {
    constructor(props) {
        super(props);
        this.state = {
            enabled: true,
            autoDetected: false,
            zone: null,
            epsg: null,
            proj: null,
            label: null,
            avgLat: null,
            avgLon: null,
            inKsa: false,
            manualZone: null,
            loading: false,
            error: null,
            zones: [],
        };
    }

    componentDidMount() {
        fetch('/api/plugins/ksa_grf17_auto/zones/')
            .then(r => r.json())
            .then(data => {
                this.setState({ zones: data.zones || [] });
            })
            .catch(err => {
                console.error('Failed to load KSA zones:', err);
            });
    }

    detectZone = (taskId) => {
        if (!taskId) return;
        this.setState({ loading: true, error: null });
        fetch(`/api/plugins/ksa_grf17_auto/detect/${taskId}/`)
            .then(r => r.json())
            .then(data => {
                if (data.detected) {
                    this.setState({
                        autoDetected: true,
                        zone: data.zone,
                        epsg: data.epsg,
                        proj: data.proj,
                        label: data.label,
                        avgLat: data.avg_lat,
                        avgLon: data.avg_lon,
                        inKsa: data.in_ksa,
                        loading: false,
                    });
                } else {
                    this.setState({
                        loading: false,
                        error: data.error || 'Could not detect zone from images',
                    });
                }
            })
            .catch(err => {
                this.setState({ loading: false, error: 'Failed to contact detection API' });
            });
    }

    handleZoneChange = (e) => {
        const zoneNum = parseInt(e.target.value);
        const zoneConfig = this.state.zones.find(z => z.zone === zoneNum);
        if (zoneConfig) {
            this.setState({
                manualZone: zoneNum,
                zone: zoneNum,
                epsg: zoneConfig.epsg,
                proj: zoneConfig.proj,
                label: zoneConfig.label,
            });
        }
    }

    handleToggle = () => {
        this.setState(prev => ({ enabled: !prev.enabled }));
    }

    render() {
        const { enabled, zone, epsg, label, avgLat, avgLon, inKsa,
                loading, error, zones, autoDetected } = this.state;

        const panelStyle = {
            border: '2px solid #2d6a4f',
            borderRadius: '8px',
            padding: '15px',
            margin: '10px 0',
            backgroundColor: enabled ? '#f0f7f4' : '#f5f5f5',
        };

        const headerStyle = {
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            marginBottom: '10px',
        };

        const badgeStyle = {
            backgroundColor: inKsa ? '#2d6a4f' : '#6c757d',
            color: 'white',
            padding: '2px 8px',
            borderRadius: '4px',
            fontSize: '12px',
        };

        return (
            <div style={panelStyle}>
                <div style={headerStyle}>
                    <strong>
                        <i className="fa fa-globe"></i> KSA-GRF17 Auto Configuration
                    </strong>
                    <label style={{ cursor: 'pointer' }}>
                        <input
                            type="checkbox"
                            checked={enabled}
                            onChange={this.handleToggle}
                        />{' '}
                        Enable
                    </label>
                </div>

                {enabled && (
                    <Fragment>
                        {loading && (
                            <p><i className="fa fa-spinner fa-spin"></i> Detecting zone from images...</p>
                        )}

                        {error && (
                            <p style={{ color: '#dc3545' }}>
                                <i className="fa fa-exclamation-triangle"></i> {error}
                            </p>
                        )}

                        {zone && (
                            <div>
                                <p>
                                    <span style={badgeStyle}>
                                        {inKsa ? 'KSA Region' : 'Outside KSA'}
                                    </span>
                                    {autoDetected && (
                                        <span style={{ marginLeft: '8px', color: '#2d6a4f', fontSize: '12px' }}>
                                            Auto-detected
                                        </span>
                                    )}
                                </p>
                                <table style={{ width: '100%', fontSize: '13px' }}>
                                    <tbody>
                                        <tr>
                                            <td><strong>UTM Zone:</strong></td>
                                            <td>{label}</td>
                                        </tr>
                                        <tr>
                                            <td><strong>EPSG:</strong></td>
                                            <td>{epsg}</td>
                                        </tr>
                                        {avgLat && (
                                            <tr>
                                                <td><strong>Center:</strong></td>
                                                <td>{avgLat}, {avgLon}</td>
                                            </tr>
                                        )}
                                    </tbody>
                                </table>
                            </div>
                        )}

                        <div style={{ marginTop: '10px' }}>
                            <label style={{ fontSize: '13px' }}>
                                Override zone:
                                <select
                                    onChange={this.handleZoneChange}
                                    value={this.state.manualZone || zone || ''}
                                    style={{ marginLeft: '8px', padding: '3px' }}
                                >
                                    <option value="">Auto-detect</option>
                                    {zones.map(z => (
                                        <option key={z.zone} value={z.zone}>
                                            Zone {z.zone}N - EPSG:{z.epsg}
                                        </option>
                                    ))}
                                </select>
                            </label>
                        </div>
                    </Fragment>
                )}
            </div>
        );
    }
}
