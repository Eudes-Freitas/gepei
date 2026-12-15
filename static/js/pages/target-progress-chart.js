(function() {
  var progress = document.getElementById('target-progress-data');
  if (progress) {
    var data = JSON.parse(progress.textContent);
    Highcharts.chart('target-progress-chart', {
      chart: {
        type: 'bar',
        height: Math.max(220, data.categories.length * 34 + 80),
        style: { fontFamily: 'Inter, Arial, sans-serif' }
      },
      title: {
        text: null
      },
      credits: {
        enabled: false
      },
      legend: {
        enabled: false
      },
      xAxis: {
        categories: data.categories,
        title: {
          text: null
        }
      },
      yAxis: {
        min: 0,
        max: 100,
        title: {
          text: 'Progresso até a meta final (%)'
        },
        gridLineColor: '#e8edf5'
      },
      tooltip: {
        formatter: function() {
          var i = this.point.index;
          return '<b>' + this.x + '</b><br/>' + data.descriptions[i] + '<br/>Progresso: <b>' + Highcharts.numberFormat(data.raw[i], 1) + '%</b><br/>Situação: ' + data.labels[i];
        }
      },
      plotOptions: {
        bar: {
          borderRadius: 4,
          pointPadding: 0.1,
          groupPadding: 0.08,
          dataLabels: {
            enabled: true,
            format: '{y:.1f}%'
          }
        }
      },
      series: [{
        name: 'Progresso',
        data: data.values.map(function(value, i) {
          return {
            y: value,
            color: data.colors[i]
          };
        })
      }]
    });
  }
}());
