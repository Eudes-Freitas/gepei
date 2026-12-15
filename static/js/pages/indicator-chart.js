(function() {
  var data = JSON.parse(document.getElementById('indicator-chart-data').textContent);
  Highcharts.setOptions({
    lang: {
      decimalPoint: ',',
      thousandsSep: '.'
    }
  });
  var series = [{
    name: 'Resultado aferido',
    data: data.result.map(function(point) {
      var item = {
        y: point.y,
        custom: point.tip
      };
      if (point.baseline) {
        item.marker = {
          symbol: 'diamond',
          radius: 7,
          fillColor: '#ffffff',
          lineColor: '#0b7285',
          lineWidth: 3
        };
      }
      return item;
    })
  }];
  if (data.has_expected) {
    series.push({
      name: 'Meta do período',
      data: data.expected,
      dashStyle: 'ShortDash',
      color: '#6b7280'
    });
  }
  Highcharts.chart('indicator-chart', {
    chart: {
      type: 'line',
      height: 340,
      style: {
        fontFamily: 'Inter, Arial, sans-serif'
      }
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
        text: 'Fim do período de aferição'
      }
    },
    yAxis: {
      title: {
        text: 'Valor'
      }
    },
    tooltip: {
      shared: true,
      formatter: function() {
        var lines = ['<b>' + this.x + '</b>'];
        this.points.forEach(function(item) {
          var extra = item.point.custom ? ' (' + item.point.custom + ')' : '';
          lines.push(item.series.name + ': <b>' + Highcharts.numberFormat(item.y, -1) + '</b>' + extra);
        });
        return lines.join('<br/>');
      }
    },
    plotOptions: {
      line: {
        dataLabels: {
          enabled: true
        }
      }
    },
    series: series
  });
}());
